"""One fixed in-memory image,20 warmups+200 runs per runtime; no capture latency."""
import argparse
import csv
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import numpy as np
from PIL import Image
from threadpoolctl import threadpool_limits
import torch
from torchvision import transforms

ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
PACK=ROOT/'app/visurex_app/static/demo/mvtec_screw/model'
sys.path.insert(0,str(ROOT/'src'))
from visurex_fewshot.backbones import DinoV2Backbone
from visurex_fewshot.detector import DetectorConfig,KShotPatchNN
CPU='12th Gen Intel(R) Core(TM) i5-12450H'
TRANSFORM=transforms.Compose([transforms.Resize(512),transforms.CenterCrop(448),transforms.ToTensor(),
    transforms.Normalize((.485,.456,.406),(.229,.224,.225))])

def cpu_score(tokens,bank):
    q=tokens.reshape(-1,384).astype('float32')
    q=q/np.maximum(np.linalg.norm(q,axis=1,keepdims=True),1e-12)
    qn=np.square(q).sum(1,keepdims=True);best=np.full(len(q),np.inf,dtype='float32')
    for start in range(0,len(bank),2048):
        b=bank[start:start+2048]
        best=np.minimum(best,(qn+np.square(b).sum(1)-2*(q@b.T)).min(1))
    return float(np.sort(np.maximum(best,0)/2)[-11:].mean())

def worker(runtime):
    target=OUT/(runtime+'.json')
    if target.exists():return
    torch.set_num_threads(4);torch.manual_seed(0)
    meta=json.loads((PACK/'bank.json').read_text());bank=np.fromfile(PACK/'bank.bin',dtype='<f4').reshape(-1,384)
    path=ROOT/'data/raw/mvtec_ad/screw/train/good/000.png'
    with Image.open(path) as original:image=original.convert('RGB').copy()
    gpu=runtime=='torch_cuda'
    if runtime=='ort_cpu':
        import onnxruntime as ort
        options=ort.SessionOptions();options.intra_op_num_threads=4;options.inter_op_num_threads=1
        encoder=ort.InferenceSession(str(PACK/'encoder.onnx'),sess_options=options,providers=['CPUExecutionProvider'])
    else:encoder=DinoV2Backbone(image_size=448,device=torch.device('cuda' if gpu else 'cpu'))
    if gpu:
        detector=KShotPatchNN(DetectorConfig(metric='cosine',aggregation='mean_top'),device='cuda')
        detector._device_bank=torch.as_tensor(bank,device='cuda');detector.grid=(32,32);detector.memory_size=len(bank)
    def check():
        inp=TRANSFORM(image).unsqueeze(0)
        if runtime=='ort_cpu':features=encoder.run(None,{'images':inp.numpy()})[0]
        else:features=encoder.embed(inp)[0]
        value=float(detector.predict(features)[0][0]) if gpu else cpu_score(features,bank)
        return value,value>meta['threshold']
    values=[];timings=[]
    with threadpool_limits(limits=4):
        for i in range(220):
            if gpu:torch.cuda.synchronize()
            began=time.perf_counter();value,_=check()
            if gpu:torch.cuda.synchronize()
            ms=1000*(time.perf_counter()-began)
            if i>=20:timings.append(ms);values.append(value)
            if (i+1)%10==0:
                (OUT/(runtime+'-progress.json')).write_text(json.dumps(dict(completed=i+1,total=220,timed_ms=timings))+'\n')
                print('TIMING',runtime,i+1,220,flush=True)
    assert len(timings)==200
    a=np.asarray(timings);rng=np.random.default_rng(20261227);draws=[]
    for _ in range(1000):
        ids=np.concatenate([(start+np.arange(10))%len(a) for start in rng.integers(0,len(a),20)])
        draws.append(np.percentile(a[ids],[50,95]))
    ci=np.quantile(draws,[.025,.975],axis=0)
    result=dict(device='GPU' if gpu else 'CPU',runtime=runtime,hardware=torch.cuda.get_device_name(0) if gpu else CPU,
        p50_ms=float(np.percentile(a,50)),p95_ms=float(np.percentile(a,95)),
        p50_ci95_lower=float(ci[0,0]),p50_ci95_upper=float(ci[1,0]),p95_ci95_lower=float(ci[0,1]),p95_ci95_upper=float(ci[1,1]),
        runs=200,warmup=20,threads=4,scope='dev laptop, scoring only, not end-to-end capture',
        image='screw/train/good/000.png',image_count=1,timings_ms=timings,score_min=min(values),score_max=max(values),
        model='ViT-S14 at448,k16,seed0',encoder_sha256=meta['encoder']['sha256'],
        created_at=datetime.now(timezone.utc).isoformat(),torch=torch.__version__,
        command=subprocess.list2cmdline(sys.argv),execution_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        bootstrap='1000 circular moving-block resamples,block10,seed20261227; repeated-run uncertainty on one image/device, not a population bound')
    if runtime=='ort_cpu':result['onnxruntime']=ort.__version__
    target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print('TIMING_DONE',runtime,result['p50_ms'],result['p95_ms'],flush=True)

def summarize():
    records=[json.loads((OUT/(name+'.json')).read_text()) for name in ('torch_cuda','torch_cpu','ort_cpu')]
    fields=['device','runtime','hardware','p50_ms','p95_ms','p50_ci95_lower','p50_ci95_upper','p95_ci95_lower','p95_ci95_upper','runs','warmup','threads','scope']
    with (OUT/'latency.csv').open('w',newline='',encoding='utf8') as f:
        writer=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');writer.writeheader();writer.writerows(records)
    lines=['# Dev laptop scoring latency','','One fixed in-memory RGB calibration image; preprocess+encoder+nearest-neighbour search+score/decision.20 warmups then200 timed runs per runtime. No disk/image decode in timing, no network/camera/app/TTS. Same448px model and16-reference bank. Four CPU math threads.','','|Runtime|Hardware|p50 ms [95% block-bootstrap CI]|p95 ms [95% CI]|','|---|---|---|---|']
    for r in records:lines.append(f"|{r['runtime']}|{r['hardware']}|{r['p50_ms']} [{r['p50_ci95_lower']}, {r['p50_ci95_upper']}]|{r['p95_ms']} [{r['p95_ci95_lower']}, {r['p95_ci95_upper']}]|")
    lines+=['','GPU uses the existing Torch CUDA patch scorer, including its CPU feature-copy/normalization path; CPU encoder rows share a NumPy exact cosine1NN search. Per-runtime JSON contains every timing,command,commit and version. CPU name was read from Win32_Processor.','Label: dev laptop, scoring only, not end-to-end capture. One image and one laptop do not establish workload or device-population latency. Intervals use1000 circular moving-block resamples with block10 and fixed seed20261227.']
    (OUT/'LATENCY.md').write_text('\n'.join(lines)+'\n',encoding='utf8')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--worker',choices=['torch_cuda','torch_cpu','ort_cpu']);args=parser.parse_args()
    if args.worker:worker(args.worker)
    else:
        for runtime in ('torch_cuda','torch_cpu','ort_cpu'):
            subprocess.run([sys.executable,'-u','-B',__file__,'--worker',runtime],check=True,timeout=2400)
        summarize()
