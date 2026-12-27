"""VisA smoke run, not pre-registered. Official 1cls split, normal-only fit/calibration."""
import argparse
import csv
from datetime import datetime, timezone
import gc
import json
import math
from pathlib import Path
import subprocess
import sys
import time

import numpy as np
from PIL import Image
from scipy.stats import beta
from sklearn.metrics import roc_auc_score
import torch
from torchvision.transforms import functional as TF

ROOT = Path(__file__).resolve().parents[2]
EXP = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src'))
from visurex_fewshot.backbones import DinoV2Backbone
from visurex_fewshot.detector import DetectorConfig, KShotPatchNN


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, indent=2) + '\n', encoding='utf8')
    for attempt in range(10):
        try:
            temporary.replace(path)
            return
        except PermissionError:
            if attempt == 9:
                raise
            time.sleep(.1 * (attempt + 1))


def tensor(path):
    with Image.open(path) as source:
        image = source.convert('RGB')
    scale = 448 / max(image.size)
    width, height = [max(1, round(v * scale)) for v in image.size]
    image = image.resize((width, height), Image.Resampling.BILINEAR)
    canvas = Image.new('RGB', (448, 448), (0, 0, 0))
    canvas.paste(image, ((448-width)//2, (448-height)//2))
    return TF.normalize(TF.to_tensor(canvas), (.485, .456, .406), (.229, .224, .225)).unsqueeze(0)


def setup(category):
    path = EXP / 'splits' / f'{category}.json'
    if path.exists():
        return json.loads(path.read_text(encoding='utf8'))
    with (EXP / '1cls.csv').open(encoding='utf8') as handle:
        rows = [r for r in csv.DictReader(handle) if r['object'] == category]
    normal = sorted([r for r in rows if r['split'] == 'train' and r['label'] == 'normal'], key=lambda r:r['image'])
    assert normal and all(r['label'] == 'normal' for r in rows if r['split'] == 'train')
    test = sorted([r for r in rows if r['split'] == 'test'], key=lambda r:r['image'])
    assert test and {r['label'] for r in test} == {'normal', 'anomaly'}
    held = set(np.random.default_rng(0).choice(len(normal), math.floor(.2*len(normal)), replace=False).tolist())
    pool = [r for i,r in enumerate(normal) if i not in held]
    cal = [r for i,r in enumerate(normal) if i in held]
    references = {str(k):np.sort(np.random.default_rng(0).choice(len(pool), k, replace=False)).tolist() for k in (8,16)}
    selected = sorted(set(references['8'] + references['16']))
    feature_rows = [pool[i] for i in selected] + cal + test
    split = dict(category=category, seed=0, pool=pool, calibration=cal, test=test,
                 references=references, selected_pool_indices=selected, feature_rows=feature_rows)
    save(path, split)
    return split


def extract(category, split, model, cache, data, commit):
    directory = cache / category
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / 'features.npy'
    meta_path = directory / 'features.json'
    rows = split['feature_rows']
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else dict(completed=0, feature_ms=[])
    if meta['completed'] == len(rows) and path.exists():
        return path, meta
    if not (EXP / 'smoke' / f'{category}.json').exists():
        shapes=[]
        for row in split['pool'][:10]:
            tokens, grid = model.embed(tensor(data / row['image']))
            assert tokens.shape == (1,1024,384) and np.isfinite(tokens).all()
            shapes.append(list(tokens.shape))
        save(EXP/'smoke'/f'{category}.json', dict(n=len(shapes), shapes=shapes, passed=True, commit=commit))
    array = np.lib.format.open_memmap(path, mode='r+' if path.exists() else 'w+', dtype='float32', shape=(len(rows),1024,384))
    times=meta['feature_ms'][:meta['completed']]
    torch.cuda.reset_peak_memory_stats()
    for i in range(meta['completed'],len(rows)):
        inp=tensor(data / rows[i]['image'])
        torch.cuda.synchronize();start=time.perf_counter()
        tokens,_=model.embed(inp)
        torch.cuda.synchronize();times.append((time.perf_counter()-start)*1000)
        assert np.isfinite(tokens).all()
        array[i]=tokens[0]
        if (i+1)%10==0 or i+1==len(rows):
            array.flush()
            meta=dict(completed=i+1,total=len(rows),feature_ms=times,commit=commit,
                      peak_cuda_bytes=torch.cuda.max_memory_allocated(),
                      timing='CPU tensor ready through GPU forward and CPU feature copy; excludes decode/resize')
            save(meta_path,meta)
            print('EXTRACT',category,i+1,len(rows),flush=True)
    del array
    return path,meta


def bootstrap(y,scores):
    rng=np.random.default_rng(20261227);good=np.flatnonzero(y==0);bad=np.flatnonzero(y==1)
    values=[]
    for _ in range(1000):
        ix=np.r_[rng.choice(good,len(good),replace=True),rng.choice(bad,len(bad),replace=True)]
        values.append(roc_auc_score(y[ix],scores[ix]))
    return np.quantile(values,[.025,.975]).tolist()


def condition(category,k,split,path,meta,commit):
    output=EXP/'rows'/f'{category}_k{k}_seed0.json'
    if output.exists():return
    start=time.perf_counter()
    features=np.load(path,mmap_mode='r')
    selected=split['selected_pool_indices'];nref=len(selected);ncal=len(split['calibration'])
    cal=features[nref:nref+ncal];test=features[nref+ncal:]
    indices=[selected.index(i) for i in split['references'][str(k)]]
    torch.cuda.reset_peak_memory_stats()
    detector=KShotPatchNN(DetectorConfig(metric='cosine',aggregation='mean_top'),0,device='cuda')
    detector.fit(np.asarray(features[indices]),(32,32))
    progress=path.parent/f'scores_k{k}.json'
    scores=json.loads(progress.read_text()) if progress.exists() else []
    for group,offset in ((cal,0),(test,ncal)):
        for i in range(max(0,len(scores)-offset),len(group)):
            scores.append(float(detector.predict(group[i:i+1])[0][0]))
            if len(scores)%10==0 or i+1==len(group):
                save(progress,scores);print('SCORE',category,k,len(scores),ncal+len(test),flush=True)
    scores=np.asarray(scores);rank=math.ceil((ncal+1)*.97)
    tau=float(np.sort(scores[:ncal])[rank-1]) if rank<=ncal else float('inf')
    y=np.asarray([int(r['label']=='anomaly') for r in split['test']]);pred=scores[ncal:]>tau
    caught=int(pred[y==1].sum());false=int(pred[y==0].sum());bad=int((y==1).sum());good=int((y==0).sum())
    timing_indices=np.r_[np.flatnonzero(y==0)[:10],np.flatnonzero(y==1)[:10]]
    detector.predict(test[timing_indices[0]:timing_indices[0]+1]);search=[]
    for i in timing_indices:
        torch.cuda.synchronize();tick=time.perf_counter();detector.predict(test[i:i+1]);torch.cuda.synchronize()
        search.append((time.perf_counter()-tick)*1000)
    feature=[meta['feature_ms'][nref+ncal+int(i)] for i in timing_indices]
    result=dict(category=category,k=str(k),seed=0,image_auroc=float(roc_auc_score(y,scores[ncal:])),
        auroc_ci=bootstrap(y,scores[ncal:]),caught=caught,defects=bad,false_alarms=false,good=good,
        recall=caught/bad,recall_lower95=float(beta.ppf(.05,caught,bad-caught+1)) if caught else 0.,
        false_alarm_rate=false/good,far_upper95=float(beta.ppf(.95,false+1,good-false)) if false<good else 1.,
        threshold=tau,calibration_n=ncal,rank=rank,bank_patches=detector.memory_size,timing_n=len(search),
        component_sum_median_ms=float(np.median(np.asarray(feature)+search)),search_median_ms=float(np.median(search)),
        feature_median_ms=float(np.median(feature)),search_ms=search,feature_ms=feature,
        peak_cuda_bytes=torch.cuda.max_memory_allocated(),device=torch.cuda.get_device_name(0),
        command=f'benchmark.py --category {category}',execution_commit=commit,elapsed_seconds=time.perf_counter()-start,completed_at=datetime.now(timezone.utc).isoformat(),
        timing_note='Sum of cached encoder cost and warm search; not fresh capture end-to-end timing',
        label='smoke run, not pre-registered; public VisA, not partner production',
        calibration_note='finite conformal 3% threshold' if rank<=ncal else 'underpowered: at least 33 calibration normals required; threshold infinity')
    (EXP/'scores').mkdir(exist_ok=True)
    np.savez_compressed(EXP/'scores'/f'{category}_k{k}_seed0.npz',scores=scores,labels=y)
    save(output,result);summarize()
    del detector,features;gc.collect();torch.cuda.empty_cache()
    print('CONDITION_DONE',category,k,result['image_auroc'],caught,bad,false,good,flush=True)


def summarize():
    rows=[json.loads(p.read_text()) for p in sorted((EXP/'rows').glob('*.json'))]
    if not rows:return
    for row in rows:row['auroc_ci_lower95'],row['auroc_ci_upper95']=row['auroc_ci']
    fields=[k for k,v in rows[0].items() if not isinstance(v,(dict,list))]
    with (EXP/'results.csv').open('w',newline='',encoding='utf8') as f:
        writer=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');writer.writeheader();writer.writerows(rows)
    lines=['# VisA results','','Smoke run, not pre-registered. One seed (0); no claim of stability across seeds or partner validation.',
        'Official 1cls split. Floor(20% train normals), RNG seed 0, held out for calibration; references from the remaining pool. DINOv2 ViT-S/14 FP32, long side 448 with centred black padding, ImageNet normalization; cosine 1-NN, mean top ceil(1% of 1024)=11 patches. No masking or augmentation. Same method/split recipe as the KolektorSDD2 smoke; 3% conformal threshold rank ceil((n_cal+1)*0.97), strict >.',
        '', '|category|k|AUROC [95% stratified bootstrap CI]|caught/defects|false alarms/good|cal n|', '|---|---|---|---|---|---|']
    for r in rows:lines.append(f"|{r['category']}|{r['k']}|{r['image_auroc']} {r['auroc_ci']}|{r['caught']}/{r['defects']}|{r['false_alarms']}/{r['good']}|{r['calibration_n']}|")
    lines+=['','CI: 1000 stratified bootstrap resamples, seed 20261227. Recall lower and false-alarm upper bounds are one-sided 95% Clopper-Pearson. These do not include reference-seed variability. Incomplete categories have no result. Timing sums separately measured encoder and warm search; n and scope are in CSV/JSON. Scores, exact splits, reference filenames and execution commits are retained.','',
        'Dataset: Zou et al., Spot-the-Difference Self-Supervised Pre-training for Anomaly Detection and Segmentation (ECCV 2022); official amazon-science/spot-diff archive, CC BY 4.0. Method follows AnomalyDINO (Damm et al., WACV 2025); this is an external-data smoke, not a novel method.']
    (EXP/'VISA_RESULTS.md').write_text('\n'.join(lines)+'\n',encoding='utf8')


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--category',required=True);args=parser.parse_args()
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    torch.set_num_threads(4);torch.manual_seed(0)
    split=setup(args.category)
    if all((EXP/'rows'/f'{args.category}_k{k}_seed0.json').exists() for k in (8,16)):
        summarize();print('CATEGORY_ALREADY_DONE',args.category,flush=True);sys.exit(0)
    data=ROOT/'artifacts/visa-download/extracted';cache=ROOT/'artifacts/visa-features'
    model=DinoV2Backbone(image_size=448,device=torch.device('cuda'))
    path,meta=extract(args.category,split,model,cache,data,commit)
    del model;gc.collect();torch.cuda.empty_cache()
    for k in (8,16):condition(args.category,k,split,path,meta,commit)
    # Only the regenerable current-category embedding cache is removed after both rows/scores exist.
    assert path.resolve().is_relative_to(cache.resolve()) and path.name=='features.npy'
    assert all((EXP/'rows'/f'{args.category}_k{k}_seed0.json').exists() and (EXP/'scores'/f'{args.category}_k{k}_seed0.npz').exists() for k in (8,16))
    path.unlink();save(path.parent/'cache_removal.json',dict(reason='Both conditions and scores retained; regenerable embeddings removed to preserve disk',at=datetime.now(timezone.utc).isoformat()))
    print('CATEGORY_DONE',args.category,flush=True)
