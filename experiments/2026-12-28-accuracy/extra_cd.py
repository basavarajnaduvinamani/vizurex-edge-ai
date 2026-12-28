"""T-EXTRA C/D: exploratory CPU timing then a fixed seed-0 reference curve.

The original CONFIG, model code, weights and Phase B results are never edited.
Completed rows are immutable; per-image receipts prevent silent score repeats.
"""
import argparse,csv,hashlib,json,os,subprocess,time
from pathlib import Path
import numpy as np
import torch
from sklearn.metrics import roc_auc_score
from threadpoolctl import threadpool_limits
import run_phaseA as R
import run_cached as C
import frozen_eval as F

OUT=R.EXP/'results/extra'
CATEGORIES=['screw','metal_nut','bottle','capsule','carpet']
KS=[8,4,1]

def now():return time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())

def commit_row(message):
    subprocess.run(['git','add','--',str(OUT.relative_to(R.ROOT))],cwd=R.ROOT,check=True)
    diff=subprocess.run(['git','diff','--cached','--quiet'],cwd=R.ROOT)
    if diff.returncode:subprocess.run(['git','commit','-m',message],cwd=R.ROOT,check=True)
    subprocess.run(['git','push','origin','HEAD:exp/2026-12-28-accuracy'],cwd=R.ROOT,check=True)

def verify():
    cfg,digest,revision=F.verify_freeze(R.EXP/'CONFIG.json')
    assert {k:cfg[k] for k in ['res','k','rot','pct','mask','layers','fp16']}==dict(res=448,k=16,rot=45,pct=96.,mask='auto',layers='last',fp16=False)
    source=Path(os.environ['VISUREX_DINOV2_SOURCE'])
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=source,text=True).strip()==cfg['dinov2_source_commit']
    weight=Path(os.environ['TORCH_HOME'])/'hub/checkpoints'/(cfg['backbone']+'_pretrain.pth')
    h=hashlib.sha256()
    with weight.open('rb') as stream:
        for block in iter(lambda:stream.read(8*1024**2),b''):h.update(block)
    assert h.hexdigest()==cfg['weight_sha256'] and torch.__version__==cfg['torch_version']
    torch.set_num_threads(4);torch.manual_seed(0);R.cv2.setNumThreads(4);threadpool_limits(4)
    OUT.mkdir(parents=True,exist_ok=True)
    return cfg,digest,revision

def check_deadline(deadline):
    if time.time()>=deadline:raise TimeoutError('T-EXTRA fixed deadline; no incomplete-row metric')

def timing_items(items):
    ordered=sorted(items,key=lambda x:x.key)
    if len(ordered)<120:raise ValueError('Need120 distinct ordered images; refuse repetition to fill100')
    return ordered[:20],ordered[20:120]

def bootstrap_auc(y,s):
    rng=np.random.default_rng(20261228);g=np.flatnonzero(y==0);b=np.flatnonzero(y==1);values=[]
    for _ in range(1000):
        ix=np.r_[rng.choice(g,len(g),True),rng.choice(b,len(b),True)]
        values.append(roc_auc_score(y[ix],s[ix]))
    return np.quantile(values,[.025,.975]).tolist()

def cpu_summary(base,records,complete):
    timed=[r for r in records if r['phase']=='TIMED'];v=np.array([r['ms'] for r in timed])
    result=dict(base,status='DONE' if complete else 'NOT RUN',n_timed=len(timed),n_warmup=sum(r['phase']=='WARMUP' for r in records),
                p50_ms=None,p95_ms=None,mean_ms=None,p50_ci95=None,p95_ci95=None,mean_ci95=None)
    if complete:
        assert len(v)==100
        rng=np.random.default_rng(20261228);blocks=np.arange(100).reshape(20,5);boot=[]
        for _ in range(1000):
            sample=v[blocks[rng.integers(0,20,20)].ravel()];boot.append([*np.percentile(sample,[50,95]),sample.mean()])
        boot=np.array(boot)
        result.update(p50_ms=float(np.percentile(v,50)),p95_ms=float(np.percentile(v,95)),mean_ms=float(v.mean()),
            p50_ci95=np.quantile(boot[:,0],[.025,.975]).tolist(),p95_ci95=np.quantile(boot[:,1],[.025,.975]).tolist(),
            mean_ci95=np.quantile(boot[:,2],[.025,.975]).tolist(),pass_1000ms=bool(np.percentile(v,95)<=1000))
    return result

def cpu(a):
    target=OUT/'cpu_latency.json'
    if target.exists():raise RuntimeError('C already has a record; no timing rerun')
    cfg,digest,freeze=verify();visible=os.environ.get('CUDA_VISIBLE_DEVICES')
    assert visible in ('','-1') and not torch.cuda.is_available()
    cpu_name=subprocess.check_output(['powershell','-NoProfile','-Command','(Get-CimInstance Win32_Processor | Select-Object -First 1).Name'],text=True).strip()
    train,_,test=F.load_items('mvtec',a.data_root,'screw');refs,_=R.reference_and_calibration(train,16,0);warm,timed=timing_items(test)
    base=dict(label='EXPLORATORY',hardware=cpu_name,torch_version=torch.__version__,threads=torch.get_num_threads(),interop_threads=torch.get_num_interop_threads(),
        experiment_code_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R.ROOT,text=True).strip(),helper_sha256=F.canonical_sha(Path(__file__)),
        config_sha256=digest,freeze_commit=freeze,bar_ms=1000,seed=0,k=16,res=448,device='cpu',cuda_visible_devices=visible,cuda_available=False,
        cuda_note='Windows recovery uses -1 to mask all devices because the initial empty-value CUDA-isolation check failed before any inference.',
        execution_note='Measured after D due the initial setup failure. D may have warmed filesystem caches;this is warm scoring,not cold-storage or a like-for-like GPU comparison.',
        warmup_keys=[i.key for i in warm],timed_keys=[i.key for i in timed],started_utc=now(),
        order='Sort full relative test paths; first20warmup,next100timed,without overlap',
        scope='Warm CPU one-image decode+resize+encode+PCAmask+cosine1NN+top1percent score;bank enrollment excluded. No ONNX,browser,camera or network claim.',
        uncertainty='1000 length5block bootstrap draws,seed20261228,conditional ordered timing on this laptop;not device-population uncertainty',
        data_limit='MVTec screw DEVELOPMENT,already scored;timing only,no independent accuracy claim')
    C.save_json(OUT/'cpu_latency_setup.json',base);records=[]
    try:
        check_deadline(a.deadline);model=R.Backbone(cfg['backbone'],448,cfg['layers'],cfg['weights'],False,'cpu')
        bank=R.build_bank(model,refs,R.rotation_angles(cfg['rot']),0,'cpu',0,False)
        assert bank.device.type=='cpu' and next(model.model.parameters()).device.type=='cpu'
        for phase,items in [('WARMUP',warm),('TIMED',timed)]:
            for item in items:
                check_deadline(a.deadline)
                values,ms,_,_=R.score_items(model,[item],bank,True,False,0,lambda:None)
                row=dict(phase=phase,key=item.key,ms=float(ms[0]),score=float(values[0]))
                with (OUT/'cpu_latency.rows.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(row)+'\n')
                records.append(row)
                if len(records)%10==0:print('C PROGRESS',len(records),120,flush=True)
        C.save_json(target,cpu_summary(base,records,True))
    except TimeoutError:
        C.save_json(target,cpu_summary(base,records,False))
    commit_row('T-EXTRA C: exploratory CPU timing record')

def baseline_rows(digest):
    output=[]
    for cat in CATEGORIES:
        path=R.EXP/'results/phaseB'/digest/'mvtec'/cat/'result.json';data=json.loads(path.read_text())
        rows=[r for r in data['rows'] if r['seed']==0];assert len(rows)==1 and data['complete'];r=rows[0]
        output.append(dict(category=cat,k=16,seed=0,status='EXISTING',image_auroc=r['auroc'],image_auroc_ci95=r['image_auroc_bootstrap_ci95'],
            caught=r['caught'],n_defect=r['n_defect'],false_alarms=r['false_alarms'],n_good=r['n_good'],threshold=r['threshold'],
            recall_cp95=r['recall_cp95'],fa_cp95=r['fa_cp95'],wall_time_s=None,source=str(path.relative_to(R.ROOT)),rerun=False))
    return output

def macros(rows):
    out={}
    for k in [16,*KS]:
        present=[r for r in rows if r['k']==k and r['status'] in ['DONE','EXISTING']]
        complete=len(present)==5 and {r['category'] for r in present}==set(CATEGORIES)
        out[str(k)]=dict(status='DONE' if complete else 'NOT RUN',n_categories=len(present),required_categories=5,
            image_auroc=float(np.mean([r['image_auroc'] for r in present])) if complete else None,
            scope='Unweighted fixed5category macro,seed0only,DEVELOPMENT;not15category or independent test evidence',ci95=None,uncertainty='Macro CI not computed;per-category conditional image bootstrap CIs provided;reference-seed variation unmeasured')
    return out

def load_document(digest):
    path=OUT/'fewshot.json'
    if path.exists():
        doc=json.loads(path.read_text());assert doc['config_sha256']==digest;return doc
    rows=baseline_rows(digest)+[dict(category=c,k=k,seed=0,status='NOT RUN') for c in CATEGORIES for k in KS]
    doc=dict(label='EXPLORATORY',config_sha256=digest,only_override='k;originalCONFIGfileunchanged',categories=CATEGORIES,k_order=KS,seed=0,
        threshold_rule='96thpercentile linear,strictgreater;held-out train normals and first48reserve unchanged fromk16',rows=rows,
        timing_scope='Row elapsed includes cache extraction on firstk8 row;subsequentkrows reuse it. Shared extraction seconds are reported separately. Not standalone per-image latency.',
        limits='Public MVTec DEVELOPMENT,already scored;seed0only,no seed variance or new product claim;cached batched features use the previously parity-validated path')
    doc['macro']=macros(rows);C.save_json(path,doc);return doc

def score_saved(model,bank,items,masking,path,deadline):
    rows=[]
    if path.exists():
        for line in path.read_text().splitlines():
            row=json.loads(line);assert np.isfinite(row['score']);rows.append(row)
    known={r['key']:r for r in rows};assert len(known)==len(rows)
    for item in items:
        if item.key in known:continue
        check_deadline(deadline);marker=path.with_suffix('.inflight.json')
        if marker.exists():
            pending=json.loads(marker.read_text())
            if pending['key'] in known:marker.unlink()
            else:raise RuntimeError('Uncertain interrupted score: no silent repeat '+pending['key'])
        marker.write_text(json.dumps(dict(key=item.key,label=item.label,time=time.time()))+'\n')
        values,_,_,_=R.score_items(model,[item],bank,masking,False,0,torch.cuda.synchronize)
        row=dict(key=item.key,label=item.label,score=float(values[0]))
        with path.open('a',encoding='utf-8') as f:f.write(json.dumps(row)+'\n')
        marker.unlink();rows.append(row);known[item.key]=row
        if len(rows)%20==0:print('D SCORE',path.name,len(rows),len(items),flush=True)
    assert set(known)=={i.key for i in items}
    return np.array([known[i.key]['score'] for i in items])

def fewshot(a):
    cfg,digest,_=verify();assert torch.cuda.is_available();doc=load_document(digest)
    model=R.Backbone(cfg['backbone'],448,cfg['layers'],cfg['weights'],False,'cuda')
    for cat in CATEGORIES:
        if all(any(r['category']==cat and r['k']==k and r['status']=='DONE' for r in doc['rows']) for k in KS):continue
        check_deadline(a.deadline);shared_start=time.perf_counter()
        train,_,test=F.load_items('mvtec',a.data_root,cat);_,cal=R.reference_and_calibration(train,16,0)
        manifest=json.loads((R.EXP/'results/phaseB'/digest/'mvtec'/cat/'manifest.json').read_text())
        assert [i.key for i in test]==manifest['tests'] and [i.key for i in cal]==manifest['calibration']
        directory=R.ROOT/'artifacts/t-extra-cache'/cat/digest[:12];angles=R.rotation_angles(cfg['rot'])
        tasks=[(i.path,angle) for i in train[:8] for angle in angles]+[(i.path,0) for i in cal+test]
        smoke=C.prefill(model,tasks[:10],directory,16,0,False)
        assert smoke['unique_files']>=1
        meta=C.prefill(model,tasks[10:],directory,16,0,False)
        C.save_json(OUT/f'{cat}_cache.json',dict(config_sha256=digest,smoke=smoke,remainder=meta,task_count=len(tasks),scope='One extraction shared across k8/4/1;not timing benchmark'))
        shared_seconds=time.perf_counter()-shared_start;cached=C.CachedBackbone(model,directory,cfg['layers'])
        R.background_mask=C.memo_mask
        for k in KS:
            row=next(r for r in doc['rows'] if r['category']==cat and r['k']==k)
            if row['status']=='DONE':continue
            check_deadline(a.deadline);start=time.perf_counter();refs,held=R.reference_and_calibration(train,k,0)
            assert [i.key for i in held]==manifest['calibration'] and [i.key for i in refs]==manifest['references'][0][:k]
            path=OUT/'fewshot_rows'/f'{cat}_k{k}';path.mkdir(parents=True,exist_ok=True)
            bank=R.build_bank(cached,refs,angles,0,'cuda',0,False);masking=R.use_mask(argparse.Namespace(mask='auto'),'mvtec',cat)
            c=score_saved(cached,bank,cal,masking,path/'calibration.jsonl',a.deadline);tau=R.threshold_from_normals(c,96)
            scores=score_saved(cached,bank,test,masking,path/'test.jsonl',a.deadline)
            y=np.array([i.label for i in test]);pred=scores>tau;nb=int(y.sum());ng=len(y)-nb;caught=int(pred[y==1].sum());fa=int(pred[y==0].sum())
            np.savez_compressed(path/'scores.npz',scores=scores,labels=y,cal_scores=c,threshold=tau,keys=np.array([i.key for i in test]))
            row.update(status='DONE',image_auroc=float(roc_auc_score(y,scores)),image_auroc_ci95=bootstrap_auc(y,scores),caught=caught,n_defect=nb,
                false_alarms=fa,n_good=ng,recall_cp95=list(R.clopper_pearson(caught,nb)),fa_cp95=list(R.clopper_pearson(fa,ng)),threshold=float(tau),n_cal=len(cal),
                wall_time_s=time.perf_counter()-start+(shared_seconds if k==8 else 0),shared_extraction_wall_s=shared_seconds if k==8 else 0,
                config_override={'k':k},finished_utc=now(),source=str((path/'scores.npz').relative_to(R.ROOT)),image_ci_note='1000 stratified image bootstrap draws,seed20261228;conditional seed0 reference set')
            doc['macro']=macros(doc['rows']);C.save_json(OUT/'fewshot.json',doc)
            commit_row(f'T-EXTRA D: {cat} k{k} seed0 EXPLORATORY')
            print('D ROW DONE',cat,k,flush=True);del bank;torch.cuda.empty_cache()
        R.background_mask=C.original_mask;C.memo_mask.cache.clear()
        # Only this task's completed, regenerable feature arrays are removed.
        assert directory.resolve().is_relative_to((R.ROOT/'artifacts/t-extra-cache').resolve())
        for array in directory.glob('*.npy'):
            if len(array.stem)==64:array.unlink()
    doc['finished_utc']=now();C.save_json(OUT/'fewshot.json',doc)
    commit_row('T-EXTRA D: completed fixed five-category curve')

def macro_intervals(doc,deadline):
    available=[k for k in [16,*KS] if doc['macro'][str(k)]['status']=='DONE'];arrays={}
    for cat in CATEGORIES:
        baseline=next(r for r in doc['rows'] if r['category']==cat and r['k']==16)
        records=list(csv.DictReader((R.ROOT/baseline['source']).with_name('scores.csv').open()))
        y=np.array([int(r['label']) for r in records]);arrays[cat,16]=(y,np.array([float(r['score_seed0']) for r in records]))
        for k in available:
            if k==16:continue
            row=next(r for r in doc['rows'] if r['category']==cat and r['k']==k)
            with np.load(R.ROOT/row['source']) as z:
                assert np.array_equal(y,z['labels']) and list(z['keys'])==[r['key'] for r in records]
                arrays[cat,k]=(y,z['scores'].copy())
    rng=np.random.default_rng(20261228);boot={k:[] for k in available}
    for iteration in range(1000):
        if iteration%100==0:check_deadline(deadline)
        scores={k:[] for k in available}
        for cat in CATEGORIES:
            y=arrays[cat,16][0];good=np.flatnonzero(y==0);bad=np.flatnonzero(y==1)
            ix=np.r_[rng.choice(good,len(good),True),rng.choice(bad,len(bad),True)]
            for k in available:scores[k].append(roc_auc_score(y[ix],arrays[cat,k][1][ix]))
        for k in available:boot[k].append(float(np.mean(scores[k])))
    for k in available:
        doc['macro'][str(k)]['ci95']=np.quantile(boot[k],[.025,.975]).tolist()
        doc['macro'][str(k)]['uncertainty']='1000 within-label image bootstrap draws,paired across k,fixed5categories,seed20261228. Conditional seed0 reference banks;not new-category or reference-seed uncertainty.'

def finish_cpu(digest):
    cpath=OUT/'cpu_latency.json'
    if not cpath.exists():
        setup=OUT/'cpu_latency_setup.json';base=json.loads(setup.read_text()) if setup.exists() else dict(config_sha256=digest,label='EXPLORATORY',bar_ms=1000)
        rows=[]
        if (OUT/'cpu_latency.rows.jsonl').exists():
            for line in (OUT/'cpu_latency.rows.jsonl').read_text().splitlines():
                try:rows.append(json.loads(line))
                except json.JSONDecodeError:break
        C.save_json(cpath,cpu_summary(base,rows,False))
    return cpath

def finalize(a):
    cfg,digest,_=verify();doc=load_document(digest);cpath=finish_cpu(digest)
    doc['macro']=macros(doc['rows'])
    if a.deadline-time.time()>60:
        try:macro_intervals(doc,a.deadline-30)
        except TimeoutError:doc['macro_ci_limit']='Deadline reached;no incomplete bootstrap interval published'
    C.save_json(OUT/'fewshot.json',doc)
    complete=sum(r['k'] in KS and r['status']=='DONE' for r in doc['rows'])
    record=dict(recorded_utc=now(),label='EXPLORATORY',rows_done=complete,rows_required=15,
        cpu_status=json.loads(cpath.read_text())['status'],d_status='DONE' if complete==15 else 'STOPPED_OR_BLOCKED',
        config_sha256=digest,original_config_unchanged=True,production='HOLD',limits='No retuning,reruns or independent test claim. Unfinished curve rows remain NOT RUN;no partial5categorymacro.')
    C.save_json(OUT/'T_EXTRA_COMPLETION.json',record);commit_row('T-EXTRA: completion or hard-stop checkpoint')
    print('T-EXTRA FINAL',complete,15,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['C','D','finalize-c','finalize']);p.add_argument('--data-root',type=Path,required=True);p.add_argument('--deadline',type=float,required=True);a=p.parse_args()
    os.environ['VISUREX_PHASE_DEADLINE_EPOCH']=str(a.deadline)
    if a.phase=='C':cpu(a)
    elif a.phase=='D':fewshot(a)
    elif a.phase=='finalize-c':
        _,digest,_=verify();finish_cpu(digest);commit_row('T-EXTRA C: interrupted timing checkpoint')
    else:finalize(a)
