import os, sys, json, time, gc, subprocess, contextlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
EXP=Path(__file__).parent
OUT=ROOT/'artifacts/2026-12-14/p1_gpu_v2'
if OUT.exists(): raise RuntimeError('Output folder exists; do not overwrite')
OUT.mkdir(parents=True)
os.environ['HF_HOME']=str(OUT/'hf_cache')
os.environ['TORCH_HOME']=str(OUT/'torch_cache')
sys.path.insert(0,str(ROOT/'src'))
import torch, timm, numpy as np
from visurex_fewshot.backbones import DinoV2Backbone
torch.backends.cuda.matmul.allow_tf32=False
torch.backends.cudnn.allow_tf32=False
torch.set_num_threads(4)
record={'torch':torch.__version__,'timm':timm.__version__,'GPU':torch.cuda.get_device_name(0),'cache_path':os.environ['HF_HOME'],'memory_before':subprocess.run(['nvidia-smi','--query-gpu=memory.used','--format=csv'],capture_output=True,text=True).stdout.strip(),'rows':[],'failures':[]}
def stats(values):
    return {'median':float(np.median(values)),'p95':float(np.percentile(values,95)),'min':float(np.min(values)),'max':float(np.max(values))}
def save():
    (OUT/'timing.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
    lines=['# DINOv2 timing','', '| model | size | grid | precision | embed_ms median | embed_ms p95 | gpu_forward_ms median | gpu_forward_ms p95 | peak MB | notes |','|---|---|---|---|---|---|---|---|---|---|']
    for r in record['rows']:
        e=r.get('embed_summary',{});g=r.get('forward_summary',{})
        lines.append('| '+' | '.join(str(x) for x in [r['model'],r['size'],r.get('grid','not run'),r['precision'],e.get('median','not run'),e.get('p95','not run'),g.get('median','not run'),g.get('p95','not run'),r.get('peak_MB','not run'),r.get('status','OK')])+' |')
    cpu=next((r for r in record['rows'] if r['precision']=='CPU, 4 threads' and r['size']==224 and 'embed_summary' in r),None)
    if cpu: lines += ['', 'CPU 224 median falls in requested 106-139 ms range: '+str(106 <= cpu['embed_summary']['median'] <=139)+'. Measured median: '+str(cpu['embed_summary']['median'])+' ms.']
    for name in ['ViT-S','ViT-B']:
        row=next((r for r in record['rows'] if r['model']==name and r['size']==448 and r['precision']=='fp32'),None)
        lines += ['',name+' 448 fp32 fits at batch 1: '+('not run' if not row else 'yes' if row.get('status')=='OK' else 'no' if row.get('status')=='OOM' else 'not run')]
    (EXP/'timing.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
names=[('ViT-S','vit_small_patch14_dinov2.lvd142m'),('ViT-B','vit_base_patch14_dinov2.lvd142m')]
for label,name in names:
  for size in [224,448]:
    model=None
    try:
      print('START',label,size,flush=True)
      torch.cuda.reset_peak_memory_stats()
      model=DinoV2Backbone(name,image_size=size,pretrained=True,device=torch.device('cuda'))
      torch.manual_seed(0);x=torch.randn(1,3,size,size)
      row={'model':label,'size':size,'grid':list(model.grid),'precision':'fp32','batch':1,'warmup':10,'n':50}
      vals=[]
      for i in range(60):
        torch.cuda.synchronize();t=time.perf_counter();model.embed(x);torch.cuda.synchronize();ms=(time.perf_counter()-t)*1000
        if i>=10:vals.append(ms)
      row.update(embed_raw_ms=vals,embed_summary=stats(vals))
      xg=x.cuda()
      for precision in ['fp32','fp16_autocast']:
        rr=row if precision=='fp32' else {'model':label,'size':size,'grid':list(model.grid),'precision':precision,'batch':1,'warmup':10,'n':50}
        try:
          vals=[]
          with torch.no_grad():
            for i in range(60):
              start,end=torch.cuda.Event(enable_timing=True),torch.cuda.Event(enable_timing=True)
              with torch.autocast('cuda',dtype=torch.float16) if precision=='fp16_autocast' else contextlib.nullcontext():
                start.record();model.model.forward_features(xg);end.record()
              torch.cuda.synchronize()
              if i>=10: vals.append(start.elapsed_time(end))
          rr.update(forward_raw_ms=vals,forward_summary=stats(vals),peak_MB=torch.cuda.max_memory_allocated()/1024**2,status='OK')
        except Exception as e:
          rr.update(status='OOM' if isinstance(e,torch.cuda.OutOfMemoryError) else 'failed: '+str(e).splitlines()[0]);record['failures'].append(rr['status'])
        record['rows'].append(rr);save(); print(rr['model'],size,precision,rr['status'],flush=True)
    except Exception as e:
      msg='OOM' if isinstance(e,torch.cuda.OutOfMemoryError) else 'failed: '+str(e).splitlines()[0]
      record['rows'].append({'model':label,'size':size,'precision':'fp32','status':msg});record['failures'].append(msg);save();print(msg,flush=True)
    finally:
      if model is not None: del model
      if 'xg' in locals():del xg
      gc.collect();torch.cuda.empty_cache()
for size in [224,448]:
    model=None
    try:
      print('CPU START',size,flush=True)
      model=DinoV2Backbone(names[0][1],image_size=size,pretrained=True,device=torch.device('cpu'))
      torch.manual_seed(0);x=torch.randn(1,3,size,size);vals=[]
      for i in range(23):
        t=time.perf_counter();model.embed(x);ms=(time.perf_counter()-t)*1000
        if i>=3:vals.append(ms)
      record['rows'].append({'model':'ViT-S','size':size,'grid':list(model.grid),'precision':'CPU, 4 threads','batch':1,'warmup':3,'n':20,'embed_raw_ms':vals,'embed_summary':stats(vals),'status':'OK'})
    except Exception as e:
      msg='failed: '+str(e).splitlines()[0];record['rows'].append({'model':'ViT-S','size':size,'precision':'CPU, 4 threads','status':msg});record['failures'].append(msg)
    finally:
      if model is not None: del model
      gc.collect();save()
print((EXP/'timing.md').read_text(),flush=True)

