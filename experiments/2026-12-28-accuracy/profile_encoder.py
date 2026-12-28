"""T-only GPU encoder lower-bound timing, not classification or E2E latency."""
from pathlib import Path
import argparse, json, time
import numpy as np
import torch
import cv2
from threadpoolctl import threadpool_limits
import run_phaseA as R

def main(data,layers='mid+last'):
    torch.set_num_threads(4);torch.manual_seed(0);cv2.setNumThreads(4);threadpool_limits(4)
    split=json.loads((R.EXP/'splits/visa_split.json').read_text(encoding='utf-8'))
    items=[]
    for cat in R.VISA_CATEGORIES:
        _,_,test=R.load_visa(data,cat,split,'tune');items.extend((cat,it) for it in test)
    chosen=np.random.default_rng(20261228).choice(len(items),20,replace=False)
    selected=[items[i] for i in chosen]
    model=R.Backbone('dinov2_vitb14',448,layers,'hub',True,'cuda')
    def prepare(it):
        x,grid=model.prepare(R.read_rgb(it.path));return x.unsqueeze(0).cuda().half(),grid
    def forward(x):
        with torch.inference_mode():
            blocks=model.model.get_intermediate_layers(x,n=[11] if layers=='last' else [5,11])
            if layers=='last':return blocks[0][0].float()
            return torch.stack([torch.nn.functional.normalize(o[0].float(),dim=-1) for o in blocks]).mean(0)
    first,_=prepare(selected[0][1])
    for _ in range(25):forward(first)
    torch.cuda.synchronize();torch.cuda.reset_peak_memory_stats()
    rows=[]
    for cat,it in selected:
        x,grid=prepare(it);torch.cuda.synchronize()
        start=torch.cuda.Event(enable_timing=True);end=torch.cuda.Event(enable_timing=True)
        start.record();features=forward(x);end.record();torch.cuda.synchronize()
        assert torch.isfinite(features).all()
        rows.append(dict(category=cat,key=it.key,grid=grid,gpu_encoder_ms=start.elapsed_time(end)))
        print('ENCODER',cat,rows[-1]['gpu_encoder_ms'],flush=True)
    times=np.array([r['gpu_encoder_ms'] for r in rows]);rng=np.random.default_rng(20261228)
    blocks=np.arange(20).reshape(5,4)
    boot=np.array([np.percentile(times[blocks[rng.integers(0,5,5)].ravel()],[50,95]) for _ in range(1000)])
    result=dict(n=20,warmup=25,layers=layers,rows=rows,p50_ms=float(np.percentile(times,50)),p95_ms=float(np.percentile(times,95)),
        p50_block_bootstrap_ci95=np.quantile(boot[:,0],[.025,.975]).tolist(),p95_block_bootstrap_ci95=np.quantile(boot[:,1],[.025,.975]).tolist(),
        bootstrap=dict(draws=1000,seed=20261228,block_length=4,blocks=5),
        peak_cuda_bytes=torch.cuda.max_memory_allocated(),device=torch.cuda.get_device_name(),
        scope=f'GPU-input-ready, batch1 forward {layers} features only. Decode/resize/transfer/PCA/search excluded; not E2E latency.',
        all_observed_encoder_runs_exceed_150ms=bool((times>150).all()),
        limits='Exploratory timing smoke n20; tail estimates underpowered, no accuracy metric. T images only; H remains unscored.',completed_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()))
    p=R.EXP/('results/gates/vitb_fp16_encoder_last.json' if layers=='last' else 'results/gates/vitb_fp16_encoder.json');assert not p.exists(),'Preserve existing timing record'
    p.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data-root',type=Path,required=True);p.add_argument('--layers',choices=['last','mid+last'],default='mid+last');a=p.parse_args();main(a.data_root,a.layers)
