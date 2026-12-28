"""Single frozen H/B evaluation. Refuses uncommitted or modified configurations.

One encoder pass per calibration/test image, shared over three reference banks.
Atomic per-image records and explicit in-flight markers prevent silent rescoring.
"""
import argparse, csv, hashlib, json, os, subprocess, time
from pathlib import Path
import numpy as np
import torch
from threadpoolctl import threadpool_limits
import run_phaseA as R
import run_cached as C

def canonical_sha(p):return hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()

def verify_ad2_receipt(root,cat,k):
    receipt=R.EXP/'acquisition'/f'{cat}.json'
    if not receipt.is_file():raise RuntimeError('AD2 acquisition receipt missing: '+cat)
    record=json.loads(receipt.read_text())
    if not record.get('complete') or record.get('category')!=cat:raise RuntimeError('AD2 category acquisition incomplete: '+cat)
    if k=='full' and record.get('train_limit',0):raise RuntimeError('Full-shot requires remaining AD2 training normals; sparse acquisition is not full-shot')
    if not record.get('files'):raise RuntimeError('AD2 receipt has no retained files')
    root=root.resolve()
    for item in record['files']:
        p=(root/item['path']).resolve()
        if not p.is_relative_to(root) or not p.is_file() or p.stat().st_size!=item['bytes']:raise RuntimeError('AD2 retained file missing or changed: '+item['path'])
    return dict(path=str(receipt),sha256=canonical_sha(receipt),archive_sha256=record.get('archive_sha256'),train_limit=record.get('train_limit',0))

def verify_freeze(path):
    path=path.resolve();raw=path.read_bytes();digest=hashlib.sha256(raw).hexdigest()
    expected=path.with_suffix('.sha256').read_text().split()[0]
    if digest!=expected:raise RuntimeError('Frozen config checksum mismatch')
    rel=path.relative_to(R.ROOT).as_posix()
    stored=subprocess.check_output(['git','show','HEAD:'+rel],cwd=R.ROOT)
    if stored!=raw:raise RuntimeError('CONFIG must be committed unchanged before evaluation')
    predictions=path.parent/'PREDICTIONS.md'
    pred_rel=predictions.relative_to(R.ROOT).as_posix()
    pred_committed=subprocess.check_output(['git','show','HEAD:'+pred_rel],cwd=R.ROOT)
    if pred_committed.replace(b'\r\n',b'\n')!=predictions.read_bytes().replace(b'\r\n',b'\n'):raise RuntimeError('PREDICTIONS must be committed unchanged before evaluation')
    config=json.loads(raw)
    for name,value in config['code_sha256'].items():
        if canonical_sha(R.EXP/name)!=value:raise RuntimeError('Code changed after freeze: '+name)
    commit=subprocess.check_output(['git','log','-1','--format=%H','--',rel],cwd=R.ROOT,text=True).strip()
    return config,digest,commit

def load_items(dataset,root,cat,index=None):
    if dataset=='visa':
        split=json.loads((R.EXP/'splits/visa_split.json').read_text(encoding='utf-8'))
        train,cal,test=R.load_visa(root,cat,split,'report')
    elif dataset=='mvtec':train,cal,test=R.load_mvtec(root,cat,'all')
    elif dataset=='mvtec_ad2':train,cal,test=R.load_mvtec_ad2(root,cat,'all')
    elif dataset=='ksdd2':
        rows=list(csv.DictReader(Path(index).open()))
        train=[R.Item(root/r['file'],0,root/r['mask'],r['file']) for r in rows if r['file'].startswith('train/') and r['defective']=='0']
        test=[R.Item(root/r['file'],int(r['defective']),root/r['mask'],r['file']) for r in rows if r['file'].startswith('test/')]
        cal=None
    else:raise ValueError(dataset)
    train=sorted(train,key=lambda x:Path(x.path).name)
    for it in train+(cal or [])+test:
        if not Path(it.path).is_file():raise FileNotFoundError(it.path)
        try:it.key=Path(it.path).relative_to(root).as_posix()
        except ValueError:pass
        if it.label and (not it.mask or not Path(it.mask).is_file()):raise RuntimeError('Missing positive ground truth: '+it.key)
    if not train or {it.label for it in test}!={0,1}:raise RuntimeError('Incomplete dataset; refuse partial category evaluation')
    return train,cal,test

def selection(train,cal,k,seeds):
    refs=[];held=cal
    for seed in seeds:
        if cal is None:r,c=R.reference_and_calibration(train,k,seed);held=c
        else:r=train if k=='full' else train[seed*int(k):(seed+1)*int(k)]
        if not r:raise RuntimeError('Empty reference bank')
        refs.append(r)
    if not held:raise RuntimeError('No held-out calibration normals')
    if len(held)<20:print('UNDERPOWERED CALIBRATION',len(held),'minimum20',flush=True)
    return refs,held

def score_groups(model,banks,item,masking):
    started=time.perf_counter();features,last,grid=model(R.read_rgb(item.path))
    keep=R.background_mask(last.cpu().numpy(),grid) if masking else np.ones(len(features),bool)
    scores=[];maps=[]
    for bank in banks:
        distances=np.zeros(len(features),np.float64)
        if keep.any():distances[keep]=R.nn_cosine_distance(features[torch.from_numpy(keep).to(features.device)],bank).cpu().numpy()
        scores.append(R.mean_top1p(distances));maps.append(distances.reshape(grid))
    torch.cuda.synchronize()
    return np.array(scores),np.stack(maps),1000*(time.perf_counter()-started)

def saved_visa_calibration(config,res,cat,seeds,n_cal):
    variant=argparse.Namespace(dataset='visa',backbone=config['backbone'],res=res,layers=config['layers'],mask='auto',rot=config['rot'],fp16=config['fp16'],weights=config['weights'],coreset=config['coreset'])
    cid=R.config_id(variant,config['k']);columns=[];sources=[]
    for seed in seeds:
        path=R.EXP/'results/scores'/cid/f'{cat}_seed{seed}_tune.npz'
        with np.load(path) as z:values=z['cal_scores'].copy()
        if values.shape!=(n_cal,) or not np.isfinite(values).all():raise RuntimeError('Saved normal calibration incomplete')
        rows=[r for r in csv.DictReader((R.EXP/'results/phaseA.csv').open()) if r['config_id']==cid and r['category']==cat and r['seed']==str(seed) and r['subset']=='tune']
        if len(rows)!=1 or abs(R.threshold_from_normals(values,config['pct'])-float(rows[0]['threshold']))>1e-12:raise RuntimeError('Saved calibration threshold mismatch')
        columns.append(values);sources.append(dict(path=str(path.relative_to(R.ROOT)),sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    return np.stack(columns,axis=1),sources

def atomic_npz(p,**data):
    tmp=p.with_suffix('.tmp');p.parent.mkdir(parents=True,exist_ok=True)
    with tmp.open('wb') as f:np.savez_compressed(f,**data)
    tmp.replace(p)

def record_images(model,banks,items,masking,directory,phase):
    directory.mkdir(parents=True,exist_ok=True)
    records=[]
    for i,it in enumerate(items):
        stem=hashlib.sha256(it.key.encode()).hexdigest();p=directory/(stem+'.npz');intent=directory/(stem+'.inflight.json')
        if p.exists():
            with np.load(p) as z:
                assert str(z['key'])==it.key
                records.append(dict(key=it.key,label=it.label,scores=z['scores'].copy(),file=str(p)))
            if intent.exists():intent.unlink()
            continue
        if intent.exists():raise RuntimeError('STOP: interrupted image may have been scored; do not silently repeat '+it.key)
        intent.write_text(json.dumps(dict(key=it.key,phase=phase,time=time.time()))+'\n')
        scores,maps,elapsed=score_groups(model,banks,it,masking)
        assert np.isfinite(scores).all() and np.isfinite(maps).all()
        atomic_npz(p,key=it.key,label=it.label,scores=scores,maps=maps,ms_shared_three_banks=elapsed)
        intent.unlink();records.append(dict(key=it.key,label=it.label,scores=scores,file=str(p)))
        if (i+1)%10==0 or i+1==len(items):print(phase,i+1,len(items),flush=True)
    return records

def summarize(records,taus,seeds,directory,dataset,category,freeze_sha,freeze_commit):
    scores=np.stack([r['scores'] for r in records]);y=np.array([r['label'] for r in records],bool)
    rows=[]
    from sklearn.metrics import roc_auc_score
    for j,seed in enumerate(seeds):
        s=scores[:,j];pred=s>taus[j];caught=int(pred[y].sum());fa=int(pred[~y].sum());nb=int(y.sum());ng=int((~y).sum())
        rec_ci=R.clopper_pearson(caught,nb);fa_ci=R.clopper_pearson(fa,ng);oracle,oracle_fa=R.oracle_recall_at_fa(s,y)
        row=dict(dataset=dataset,category=category,seed=seed,n_defect=nb,n_good=ng,auroc=float(roc_auc_score(y,s)),
            threshold=float(taus[j]),caught=caught,recall=caught/nb,recall_cp95=list(rec_ci),false_alarms=fa,false_alarm_rate=fa/ng,fa_cp95=list(fa_ci),
            oracle_recall_at_5fa=oracle,oracle_fa=oracle_fa,oracle_label='ORACLE,test-set-chosen,not deployment threshold',
            point_bar_pass=bool(caught/nb>=.9 and fa/ng<=.05),product_claim_supported=False,
            freeze_sha256=freeze_sha,freeze_commit=freeze_commit,
            limits='Public benchmark,not partner parts; CP assumes independent images. AD2 repeated lighting views are dependent; no product claim from image CP intervals.')
        row['under_300_defects']=nb<300
        per_type={}
        if dataset=='mvtec':
            for kind in sorted({Path(r['key']).parent.name for r in records if r['label']}):
                ix=np.array([i for i,r in enumerate(records) if r['label'] and Path(r['key']).parent.name==kind]);x=int(pred[ix].sum())
                per_type[kind]=dict(caught=x,n=len(ix),recall=x/len(ix),cp95=list(R.clopper_pearson(x,len(ix))))
        row['per_defect_type']=per_type
        row['defect_type_status']='folder labels' if per_type else 'NOT FOUND: binary anomaly label is not a defect subtype'
        rng=np.random.default_rng(20261228);good=np.flatnonzero(~y);bad=np.flatnonzero(y);boot=[];rec_boot=[];fa_boot=[]
        clusters={}
        if dataset=='mvtec_ad2':
            for i,r in enumerate(records):clusters.setdefault((r['label'],Path(r['key']).stem.split('_',1)[0]),[]).append(i)
            good_groups=[v for (label_value,_),v in clusters.items() if not label_value]
            bad_groups=[v for (label_value,_),v in clusters.items() if label_value]
        for _ in range(1000):
            if dataset=='mvtec_ad2':
                ix=np.concatenate([good_groups[i] for i in rng.integers(0,len(good_groups),len(good_groups))]+[bad_groups[i] for i in rng.integers(0,len(bad_groups),len(bad_groups))])
            else:ix=np.r_[rng.choice(good,len(good),replace=True),rng.choice(bad,len(bad),replace=True)]
            boot.append(roc_auc_score(y[ix],s[ix]))
            rec_boot.append(float(pred[ix][y[ix]].mean()));fa_boot.append(float(pred[ix][~y[ix]].mean()))
        row['image_auroc_bootstrap_ci95']=np.quantile(boot,[.025,.975]).tolist()
        row['recall_bootstrap_ci95']=np.quantile(rec_boot,[.025,.975]).tolist();row['fa_bootstrap_ci95']=np.quantile(fa_boot,[.025,.975]).tolist()
        row['bootstrap_note']='1000 within-label draws,seed20261228; AD2 resamples filename-prefix part groups retaining all lighting views; others image-level as available identifiers'
        if dataset=='mvtec_ad2':row['n_defect_part_groups']=len(bad_groups);row['n_good_part_groups']=len(good_groups)
        rows.append(row)
    with (directory/'scores.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(['key','label']+[f'score_seed{s}' for s in seeds]+[f'flag_seed{s}' for s in seeds])
        for i,r in enumerate(records):w.writerow([r['key'],r['label'],*scores[i].tolist(),*(scores[i]>taus).astype(int).tolist()])
    C.save_json(directory/'result.json',dict(complete=True,rows=rows,reference_seed_mean_auroc=float(np.mean([r['auroc'] for r in rows])),reference_seed_std_ddof1=float(np.std([r['auroc'] for r in rows],ddof=1)),
        n_unique_images=len(records),n_reference_seeds=len(seeds),
        sample_size_note='Three reference models evaluate the same images; do not count them as3xindependent images',
        pixel_status='Pending CPU analysis of saved patch maps; no additional inference authorized',
        novelty='Published AnomalyDINO-based method; this is evaluation,not a new foundational method'))

def run(a):
    config,digest,commit=verify_freeze(a.config)
    overrides=config.get('overrides',{})
    if set(overrides)-{'visa'}:raise RuntimeError('Only VisA-T-selected resolution overrides are supported')
    for value in overrides.get('visa',{}).values():
        if set(value)!={'res'} or value['res']!=672:raise RuntimeError('Unexpected override; no silent backbone/router change')
    source=Path(os.environ['VISUREX_DINOV2_SOURCE'])
    revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=source,text=True).strip()
    if revision!=config['dinov2_source_commit']:raise RuntimeError('DINOv2 source differs from freeze')
    weight=Path(os.environ['TORCH_HOME'])/'hub/checkpoints'/(config['backbone']+'_pretrain.pth')
    hasher=hashlib.sha256()
    with weight.open('rb') as f:
        for chunk in iter(lambda:f.read(8*1024**2),b''):hasher.update(chunk)
    if hasher.hexdigest()!=config['weight_sha256']:raise RuntimeError('Backbone weights differ from freeze')
    if torch.__version__!=config['torch_version']:raise RuntimeError('PyTorch version differs from freeze')
    threadpool_limits(4);torch.set_num_threads(4);torch.manual_seed(0);R.cv2.setNumThreads(4)
    model=R.Backbone(config['backbone'],config['res'],config['layers'],config['weights'],config['fp16'],'cuda')
    models={config['res']:model}
    seeds=config['seeds'];k=config['k'];root=a.data_root.resolve()
    for cat in a.categories:
        acquisition=verify_ad2_receipt(root,cat,k) if a.dataset=='mvtec_ad2' else None
        resolution=overrides.get(a.dataset,{}).get(cat,{}).get('res',config['res'])
        if resolution not in models:models[resolution]=R.Backbone(config['backbone'],resolution,config['layers'],config['weights'],config['fp16'],'cuda')
        model=models[resolution]
        out=a.output/digest/a.dataset/cat
        if (out/'result.json').exists():print('COMPLETE SKIP',cat,flush=True);continue
        train,cal,test=load_items(a.dataset,root,cat,a.index)
        refs,cal=selection(train,cal,k,seeds)
        if a.dataset=='ksdd2':masking=False
        else:masking=R.use_mask(argparse.Namespace(mask=config['mask']),a.dataset,cat)
        all_refs={it.key:it for group in refs for it in group}
        angles=R.rotation_angles(config['rot']);directory=a.reference_cache/digest/a.dataset/cat
        C.prefill(model,[(it.path,angle) for it in all_refs.values() for angle in angles],directory,8 if config['fp16'] else 16,0,config['layers']!='last')
        cached=C.CachedBackbone(model,directory,config['layers'])
        banks=[R.build_bank(cached,r,angles,config['coreset'] if k=='full' else 0,'cuda',seed,config['fp16']) for seed,r in zip(seeds,refs)]
        # Banks fitted only to normals; no test data has been encoded at this point.
        calibration_sources=None
        if a.dataset=='visa' and config.get('visa_calibration_reuse'):
            cs,calibration_sources=saved_visa_calibration(config,resolution,cat,seeds,len(cal))
        else:
            calibration=record_images(model,banks,cal,masking,out/'calibration','CALIBRATION')
            cs=np.stack([r['scores'] for r in calibration])
        taus=np.array([R.threshold_from_normals(cs[:,j],config['pct']) for j in range(len(seeds))])
        C.save_json(out/'manifest.json',dict(freeze_sha256=digest,freeze_commit=commit,dataset=a.dataset,category=cat,
            references=[[it.key for it in r] for r in refs],calibration=[it.key for it in cal],tests=[it.key for it in test],thresholds=taus.tolist(),n_cal=len(cal),masking=masking,
            input_smaller_edge=resolution,
            acquisition=acquisition,
            calibration_sources=calibration_sources,
            pixels=dict(shorter_side=config.get('pixel_side',256),gaussian_sigma=4,region_connectivity=8,fpr_limit=.3),
            subset='H,seen by older baselines' if a.dataset=='visa' else 'DEVELOPMENT,previously seen' if a.dataset in ['mvtec','ksdd2'] else 'new version public AD2 evaluation'))
        records=record_images(model,banks,test,masking,out/'test','TEST')
        summarize(records,taus,seeds,out,a.dataset,cat,digest,commit)
        print('CATEGORY COMPLETE',a.dataset,cat,flush=True)
        del banks;torch.cuda.empty_cache()
        assert directory.resolve().is_relative_to(a.reference_cache.resolve())
        for array in directory.glob('*.npy'):
            if len(array.stem)==64 and all(c in '0123456789abcdef' for c in array.stem):
                assert array.resolve().is_relative_to(a.reference_cache.resolve());array.unlink()
        C.save_json(directory/'CACHE_REMOVAL.json',dict(reason='All frozen category scores saved; only regenerable reference arrays removed',time=time.time()))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--config',type=Path,required=True);p.add_argument('--dataset',choices=['visa','mvtec','ksdd2','mvtec_ad2'],required=True);p.add_argument('--data-root',type=Path,required=True);p.add_argument('--categories',nargs='+',required=True);p.add_argument('--index',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--reference-cache',type=Path,required=True);run(p.parse_args())
