"""Dev-only ensemble and paired source-image bootstrap; never evaluate screw test."""
import argparse
import csv
import gc
import json
from pathlib import Path
import subprocess
import sys
import time

import numpy as np
from PIL import Image
from sklearn.metrics import roc_auc_score
import torch
from torchvision import transforms

import dev_search as d

def rows():
    return [json.loads(p.read_text()) for p in sorted((d.EXP/'dev_rows').glob('*.json'))]

def groups():
    result={}
    for row in rows(): result.setdefault(row['config']['name'],[]).append(row)
    return {name:sorted(values,key=lambda r:r['seed']) for name,values in result.items()}

def cdf(good,values):
    return np.searchsorted(np.sort(good),values,side='right')/len(good)

def online(model,config,row):
    with Image.open(d.safe_path(d.ROOT/row['path'])) as source:
        image=source.convert('RGB')
    if config.get('tile'):
        pixels=np.asarray(image);h,w=pixels.shape[:2]
        pixels=np.pad(pixels,((max(0,(896-h)//2),max(0,896-h-(896-h)//2)),
                             (max(0,(896-w)//2),max(0,896-w-(896-w)//2)),(0,0)),mode='edge')
        h,w=pixels.shape[:2]
        image=Image.fromarray(pixels).crop(((w-896)//2,(h-896)//2,(w+896)//2,(h+896)//2))
        views=[image.crop((x,y,x+448,y+448)) for y in (0,448) for x in (0,448)]
        transform=transforms.Compose([transforms.ToTensor(),transforms.Normalize((.485,.456,.406),(.229,.224,.225))])
    else:
        views=[image];transform=d.transform_for(config['size'])
    return np.concatenate([model.embed(transform(v).unsqueeze(0))[0] for v in views])

def ensemble(seed,device='cuda'):
    output=d.EXP/'dev_rows'/f'c7_rank_ensemble-{seed}.json'
    if output.exists(): return
    execution_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=d.ROOT,text=True).strip()
    complete={n:rs for n,rs in groups().items() if len(rs)==3 and n!='c7_rank_ensemble'}
    assert all(c['name'] in complete for c in d.CONFIGS)
    assert 'c5_mask' in complete and 'c6_tiles' in complete
    def best(family):
        choices=[rs for rs in complete.values() if rs[0]['config']['family']==family]
        return max(choices,key=lambda rs:np.mean([r['pauc'] for r in rs]))[0]['config']
    configs=[best('patchcore'),best('dino')]
    manifest=d.setup()
    labels=np.array([r['label'] for r in manifest['images']])
    arrays=[];good_scores=[];detectors=[];models=[];cross_features=[];cross_cached_scores=[]
    torch.set_num_threads(4);torch.manual_seed(seed);np.random.seed(seed)
    torch.cuda.reset_peak_memory_stats()
    for config in configs:
        saved=np.load(d.EXP/'dev_scores'/f"{config['name']}-{seed}.npz")
        assert np.array_equal(saved['labels'],labels)
        arrays.append(saved['scores'])
        good_scores.append(saved['scores'][labels==0])
        pool,meta=d.extract(config,[dict(path=p) for p in manifest['pool']],'pool',device=device)
        detectors.append(d.fit_detector(config,seed,pool,meta['grid'],device))
        if config.get('tile'):
            index=json.loads((d.EXP/'dev_tiling_cross_index.json').read_text())
            assert index['config']==config and index['images']==manifest['cross_category_defects']
            cross_cached_scores.append(np.load(d.EXP/'dev_tiling_cross_scores.npz')['scores'][seed])
            cross_features.append(None)
        else:
            cross,_=d.extract(config,manifest['cross_category_defects'],'cross',device=device)
            cross_features.append(cross);cross_cached_scores.append(None)
        models.append(d.backbone(config,device))
    scores=np.mean([cdf(good,values) for good,values in zip(good_scores,arrays)],axis=0)
    result=d.metrics(scores,labels)
    ids=[*range(10),*range(64,74)]
    def run_one(index):
        component=[]
        for config,model,detector in zip(configs,models,detectors):
            feature=online(model,config,manifest['images'][index])
            component.append(d.score_features(detector,feature))
        # Exact fitted-bank/cache parity: do not silently time another model.
        for expected,actual in zip(arrays,component):
            assert np.isclose(expected[index],actual,atol=1e-5,rtol=1e-5),(index,expected[index],actual)
        return np.mean([cdf(good,np.array([value]))[0] for good,value in zip(good_scores,component)])
    run_one(ids[0])
    timings=[]
    for index in ids:
        if device=='cuda': torch.cuda.synchronize()
        began=time.perf_counter();run_one(index)
        if device=='cuda': torch.cuda.synchronize()
        timings.append(1000*(time.perf_counter()-began))
    sanity={}
    for i,item in enumerate(manifest['cross_category_defects']):
        values=[float(cached[i]) if cached is not None else d.score_features(detector,features[i])
                for detector,features,cached in zip(detectors,cross_features,cross_cached_scores)]
        rank=float(np.mean([cdf(good,np.array([value]))[0] for good,value in zip(good_scores,values)]))
        sanity.setdefault(item['category'],[]).append(rank)
    result.update(config=dict(name='c7_rank_ensemble',family='ensemble',components=configs),seed=seed,
        gpu_ms_median=float(np.median(timings)) if device=='cuda' else None,
        hybrid_cpu_search_ms_median=float(np.median(timings)) if device=='cpu' else None,
        timing_n=20,timing_ms=timings,timing_scope='Warm sequential decode/transform, both GPU encoders, both searches and rank aggregation; not camera/app capture latency',
        peak_gpu_mb=torch.cuda.max_memory_allocated()/1024**2,cpu_search_fallback=device=='cpu',
        n_good=64,n_synthetic_defects=128,execution_commit=execution_commit,
        command=subprocess.list2cmdline(sys.argv),
        ood_sanity={cat:dict(n=len(v),above_dev_threshold=int(np.sum(np.asarray(v)>result['tau']))) for cat,v in sanity.items()},
        ood_caveat='Cross-category defects compared against screw references, not transfer accuracy.',
        rank_rule='Mean of component empirical CDF ranks against each component\'s 64 dev-good scores; same dev set used for selection and threshold, exploratory only')
    np.savez_compressed(d.EXP/'dev_scores'/f'c7_rank_ensemble-{seed}.npz',scores=scores,labels=labels,
                        clusters=np.array([r['cluster'] for r in manifest['images']]))
    d.write_json(output,result)
    print('ENSEMBLE COMPLETE',seed,result['pauc'],flush=True)

def summary():
    grouped=groups()
    complete={n:rs for n,rs in grouped.items() if len(rs)==3}
    baseline='c1_dino448_k16'
    assert baseline in complete
    arrays={name:[np.load(d.EXP/'dev_scores'/f'{name}-{seed}.npz') for seed in range(3)] for name in complete}
    y=arrays[baseline][0]['labels'];clusters=arrays[baseline][0]['clusters']
    unique=np.unique(clusters)
    assert len(unique)==64
    for samples in arrays.values():
        for sample in samples:
            assert np.array_equal(sample['labels'],y) and np.array_equal(sample['clusters'],clusters)
    rng=np.random.default_rng(20261227)
    indices=[np.concatenate([np.flatnonzero(clusters==c) for c in rng.choice(unique,len(unique),replace=True)]) for _ in range(1000)]
    distributions={}
    for name,samples in arrays.items():
        values=[]
        for ix in indices:
            values.append([np.mean([roc_auc_score(y[ix],s['scores'][ix]) for s in samples]),
                           np.mean([roc_auc_score(y[ix],s['scores'][ix],max_fpr=.05) for s in samples])])
        distributions[name]=np.asarray(values)
    table=[]
    for name,rs in complete.items():
        ci=np.quantile(distributions[name],[.025,.975],axis=0)
        delta=distributions[name][:,1]-distributions[baseline][:,1]
        table.append(dict(config=name,seeds=[r['seed'] for r in rs],mean_auroc=float(np.mean([r['auroc'] for r in rs])),
             auroc_ci=ci[:,0].tolist(),mean_pauc=float(np.mean([r['pauc'] for r in rs])),pauc_ci=ci[:,1].tolist(),
             delta_pauc_vs_baseline=float(np.mean([r['pauc'] for r in rs])-np.mean([r['pauc'] for r in complete[baseline]])),
             paired_delta_ci=np.quantile(delta,[.025,.975]).tolist(),
             recall_by_seed=[r['recall'] for r in rs],false_alarm_by_seed=[r['fa'] for r in rs],
             gpu_median_ms_by_seed=[r['gpu_ms_median'] for r in rs],
             cpu_fallback_by_seed=[r['cpu_search_fallback'] for r in rs],peak_gpu_mb=max((r['peak_gpu_mb'] for r in rs if r['peak_gpu_mb'] is not None),default=None)))
    winner=max(table,key=lambda r:r['mean_pauc'])
    all_complete=len(complete)==9
    record=dict(complete=all_complete,conditions=len(rows()),groups=table,winner=winner['config'] if all_complete else None,
        command=subprocess.list2cmdline(sys.argv),execution_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=d.ROOT,text=True).strip(),
        bootstrap=dict(draws=1000,seed=20261227,clusters=64,rule='paired resampling of source-image clusters; each cluster has one good and two synthetic images; average over fixed seeds0/1/2'),
        limits='Exploratory dev selection, not multiplicity-adjusted or confirmatory. No prospective power target was registered. Synthetic defects are not real screw defects; no screw test images were opened.')
    d.write_json(d.EXP/'dev_summary.json',record)
    with (d.EXP/'DEV_RESULTS.csv').open('w',newline='') as f:
        fields=['config','seed','auroc','pauc','recall','fa','gpu_ms_median','hybrid_cpu_search_ms_median','timing_n','peak_gpu_mb','execution_commit','command']
        writer=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');writer.writeheader()
        for r in rows(): writer.writerow(dict(r,config=r['config']['name']))
    lines=['# Dev-only search results', '', 'COMPLETE' if all_complete else 'IN PROGRESS: no selected winner until every planned condition is complete.', '',
        '|Config|Mean AUROC [95% CI]|Mean standardized pAUC to 5% FPR [95% CI]|Paired pAUC difference vs candidate1 [95% CI]|Recall by seed|False-alarm rate by seed|GPU median ms by seed (n20 each)|',
        '|---|---|---|---|---|---|---|']
    for r in table:
        lines.append(f"|{r['config']}|{r['mean_auroc']} {r['auroc_ci']}|{r['mean_pauc']} {r['pauc_ci']}|{r['delta_pauc_vs_baseline']} {r['paired_delta_ci']}|{r['recall_by_seed']}|{r['false_alarm_by_seed']}|{r['gpu_median_ms_by_seed']}|")
    lines+=['',json.dumps(record['bootstrap']), '',record['limits'], '',
        'All conditions use64 held-out train-good source images and128 synthetic positives; the remaining256 train-good images form references. Scratch placement is a dark-foreground heuristic, not thread annotation. OOD sanity counts for metal_nut and grid are separate in each row and are not transfer accuracy.',
        'Mask ablation uses the repository reference-fitted PCA foreground approximation: centre-oriented first principal component, positive projection retained for query aggregation; reference bank remains unchanged. It is not an exact AnomalyDINO mask reproduction.',
        'Base candidates report cached feature-extraction-plus-search component timing; ensemble reports a real warm sequential replay including both encoders. Neither is glasses/app capture latency. CPU fallbacks remain explicitly labelled.',
        'Timing medians have n=20 per seed; raw base-query search durations were not retained, so timing confidence intervals are not available. These are single-laptop component measurements, not a device-population comparison.',
        'Tiling uses four native 448px crops from a centred 896px square, with edge padding only when the source is smaller. It does not cover the outer border of images larger than 896px; no full-image coverage claim is made.',
        'To avoid a tiled-feature cache larger than available disk, tiled images are embedded once and scored against the three seed banks in the same process. Their reported memory peak includes all three banks, so it is conservative and not comparable to a single-bank deployment. Scores and raw timing components are retained in dev_tiling_timings.json.',
        'Sources: dev_rows/*.json, dev_scores/*.npz, dev_split.json, dev_base_selection.json, dev_summary.json. Commands/commits/seeds in each row. Norm-cache and fit-helper equivalence smokes are in dev_sampler_smoke.json and dev_fit_smoke.json.',
        'No test-set run is authorized here. A new locked preregistration is needed before evaluating a selected configuration on screw test. That public test set was already inspected in earlier project work; preregistration cannot restore an independent unseen holdout. A fresh real-part holdout is needed for independent confirmation.']
    if all_complete: lines+=['',f"Exploratory selection by mean dev pAUC: {winner['config']}. Paired difference interval: {winner['paired_delta_ci']}. This interval is conditioned on dev selection and is not independent confirmation."]
    (d.EXP/'DEV_RESULTS.md').write_text('\n'.join(lines)+'\n')
    print('SUMMARY',len(rows()),'conditions',len(complete),'complete groups',flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('mode',choices=['ensemble','summary']);parser.add_argument('--seed',type=int,default=0)
    args=parser.parse_args()
    if args.mode=='summary': summary()
    else:
        try: ensemble(args.seed)
        except torch.cuda.OutOfMemoryError:
            gc.collect();torch.cuda.empty_cache();ensemble(args.seed,'cpu')
