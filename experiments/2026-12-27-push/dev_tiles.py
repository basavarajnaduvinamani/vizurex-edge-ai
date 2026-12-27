"""Score fixed native tiles once against all seeds without a near-capacity feature cache."""
from datetime import datetime, timezone
import gc
import json
from pathlib import Path
import subprocess
import time

import numpy as np
import torch

import dev_search as d
from dev_finalize import online


def stream_all_seeds(config,device='cuda'):
    outputs=[d.EXP/'dev_rows'/f'c6_tiles-{seed}.json' for seed in range(3)]
    if all(p.exists() for p in outputs):return
    torch.set_num_threads(4);torch.manual_seed(0);np.random.seed(0)
    manifest=d.setup();labels=np.array([r['label'] for r in manifest['images']])
    assert len(labels)==192 and int((labels==0).sum())==64 and int((labels==1).sum())==128
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=d.ROOT,text=True).strip()
    if device=='cuda':torch.cuda.reset_peak_memory_stats()
    pool,meta=d.extract(config,[dict(path=p) for p in manifest['pool']],'pool',device=device)
    detectors=[]
    for seed in range(3):
        torch.manual_seed(seed);np.random.seed(seed)
        detectors.append(d.fit_detector(config,seed,pool,meta['grid'],device))
        print('TILE_BANK_READY',seed,detectors[-1].memory_size,flush=True)
        gc.collect()
        if device=='cuda':torch.cuda.empty_cache()
    del pool
    model=d.backbone(config,device)
    progress=d.CACHE/f'tiles-stream-{device}.json'
    state=json.loads(progress.read_text()) if progress.exists() else dict(config=config,
        dev=[[],[],[]],cross=[[],[],[]],feature_ms=[],search_ms=[[],[],[]],execution_commits=[])
    assert state['config']==config
    if commit not in state['execution_commits']:state['execution_commits'].append(commit)
    assert len({len(s) for s in state['dev']})==1 and len({len(s) for s in state['cross']})==1
    assert len(state['feature_ms'])==len(state['dev'][0])
    for _ in range(3):online(model,config,manifest['images'][0])
    smoke=[]
    for group,rows in (('dev',manifest['images']),('cross',manifest['cross_category_defects'])):
        start=len(state[group][0])
        for i in range(start,len(rows)):
            if device=='cuda':torch.cuda.synchronize()
            began=time.perf_counter();features=online(model,config,rows[i])
            if device=='cuda':torch.cuda.synchronize()
            feature_ms=1000*(time.perf_counter()-began)
            values=[];search=[]
            for seed,detector in enumerate(detectors):
                if device=='cuda':torch.cuda.synchronize()
                began=time.perf_counter();value=d.score_features(detector,features)
                if device=='cuda':torch.cuda.synchronize()
                search.append(1000*(time.perf_counter()-began));values.append(value)
            if group=='dev' and i<10:
                assert len(features)==4 and np.isfinite(features).all()
                per_view=[float(detectors[0].predict(tokens[None])[0][0]) for tokens in features]
                assert len(per_view)==4 and max(per_view)==values[0]
                smoke.append(dict(per_tile_scores=per_view,max_score=values[0],shape=list(features.shape),source=rows[i]['path']))
                if i==9:
                    d.write_json(d.EXP/'dev_tiling_smoke.json',dict(n_images=10,n_tiles=4,seed=0,
                        cases=smoke,finite=True,identical_max_rule=True,execution_commit=commit))
            for seed in range(3):state[group][seed].append(values[seed])
            if group=='dev':
                state['feature_ms'].append(feature_ms)
                for seed in range(3):state['search_ms'][seed].append(search[seed])
            if (i+1)%10==0 or i+1==len(rows):
                d.write_json(progress,state);print('TILES_STREAM',group,i+1,len(rows),flush=True)
            del features
    assert all(len(s)==192 for s in state['dev'])
    assert all(len(s)==len(manifest['cross_category_defects']) for s in state['cross'])
    ids=[*range(10),*range(64,74)]
    peak=torch.cuda.max_memory_allocated()/1024**2 if device=='cuda' else None
    timing_record=dict(device=device,feature_ms=state['feature_ms'],search_ms_by_seed=state['search_ms'],
                       timing_ids=ids,execution_commits=state['execution_commits'],completed_at=datetime.now(timezone.utc).isoformat())
    d.write_json(d.EXP/'dev_tiling_timings.json',timing_record)
    np.savez_compressed(d.EXP/'dev_tiling_cross_scores.npz',scores=np.asarray(state['cross']))
    d.write_json(d.EXP/'dev_tiling_cross_index.json',dict(config=config,
        images=manifest['cross_category_defects'],execution_commits=state['execution_commits']))
    for seed,output in enumerate(outputs):
        if output.exists():continue
        scores=np.asarray(state['dev'][seed]);result=d.metrics(scores,labels)
        durations=[state['feature_ms'][i]+state['search_ms'][seed][i] for i in ids]
        rng=np.random.default_rng(20261227)
        ci=np.quantile([np.median(rng.choice(durations,len(durations),replace=True)) for _ in range(1000)],[.025,.975]).tolist()
        sanity={}
        for item,value in zip(manifest['cross_category_defects'],state['cross'][seed]):
            sanity.setdefault(item['category'],[]).append(value)
        row=dict(config=config,seed=seed,**result,gpu_ms_median=float(np.median(durations)) if device=='cuda' else None,
                 hybrid_cpu_search_ms_median=float(np.median(durations)) if device=='cpu' else None,
                 timing_n=len(durations),timing_median_ci95=ci,peak_gpu_mb=peak,
                 cpu_search_fallback=device=='cpu',n_good=64,n_synthetic_defects=128,
                 command=f'dev_search.py --worker <c6_tiles config> --seed <first incomplete seed>; all three fixed seeds scored together',
                 execution_commit=commit,source_execution_commits=state['execution_commits'],
                 ood_sanity={cat:dict(n=len(v),above_dev_threshold=int(np.sum(np.asarray(v)>result['tau']))) for cat,v in sanity.items()},
                 ood_caveat='Cross-category defects compared against screw references, not transfer accuracy.',
                 execution_note='One image embedded once then scored against three fixed-seed banks; scores checkpointed every ten images; no giant tiled-feature cache.',
                 memory_scope='Encoder and all three seed banks co-resident; conservative shared-process peak, not comparable to a single-bank deployment.')
        (d.EXP/'dev_scores').mkdir(exist_ok=True)
        np.savez_compressed(d.EXP/'dev_scores'/f'c6_tiles-{seed}.npz',scores=scores,labels=labels,
                            clusters=np.array([r['cluster'] for r in manifest['images']]))
        d.write_json(output,row)
        print('COMPLETE c6_tiles',seed,row['pauc'],flush=True)
    del model,detectors;gc.collect()
    if device=='cuda':torch.cuda.empty_cache()
