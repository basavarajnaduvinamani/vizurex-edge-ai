import datetime as dt, json, pathlib, re, sys
from run_capped import run, now

ROOT=pathlib.Path(__file__).resolve().parents[3]
REPORT=pathlib.Path(__file__).resolve().parent
ART=ROOT/'artifacts/2026-12-14/p3'
PY=r'C:\visurex-ext\venv-p3\Scripts\python.exe'
CLONE=r'C:\visurex-ext\MuSc'
DEADLINE=dt.datetime.fromisoformat('2026-12-14T00:56:01+00:00')

def left(): return (DEADLINE-dt.datetime.now(dt.timezone.utc)).total_seconds()
def timeline(s):
    with (REPORT/'timeline.txt').open('a') as f: f.write(now()+' '+s+'\n')

configs=[('C0','dinov2_vitb14',336,4),('F1','dinov2_vitb14',336,1),('F2','dinov2_vits14',336,1),('F3','dinov2_vits14',224,1)]
records=[]
i=0
stop=False
for cat in ['bottle','metal_nut','screw']:
    if stop or left()<60:
        records.append(dict(method='MuSc',category=cat,status='not run (time box or Stage A stopped after F3 OOM)'))
        continue
    retried=False
    while True:
        cfg,backbone,size,batch=configs[i]
        suffix='_retry' if retried else ''
        out=ART/'musc'/cfg/(cat+suffix)
        if out.exists(): raise FileExistsError(out)
        log=ART/'logs'/f'musc_{cfg}_{cat}{suffix}.log'
        command=[PY,'examples/musc_main.py','--device','0','--data_path',str(ROOT/'data/raw/mvtec_ad'),'--dataset_name','mvtec_ad','--class_name',cat,'--backbone_name',backbone,'--feature_layers','2','5','8','11','--img_resize',str(size),'--divide_num','1','--r_list','1','3','5','--batch_size',str(batch),'--output_dir',str(out),'--vis','False','--save_excel','True']
        timeline(f'Stage A {cfg} {cat} start')
        s=run(command,CLONE,log,min(1200,left()-30))
        text=log.read_text(encoding='utf-8',errors='replace')
        errors=re.findall(r'^(?:[\w.]+Error|[\w.]+Exception):.*$',text,re.M)
        error=errors[0] if errors else 'process exited without parsed metrics'
        status='ran' if s['returncode']==0 and 'image-level, auroc:' in text else 'failed: '+error
        if s['capped']: status='killed at 20-min cap' if s['cap_seconds']>=1200 else 'not run (global time box interrupted run)'
        oom='CUDA out of memory' in text or 'CUDA error: out of memory' in text
        if oom: status='CUDA out of memory'
        rec=dict(method='MuSc',config=cfg,backbone=backbone,img_size=size,batch=batch,category=cat,status=status,log=str(log),output_dir=str(out),**s)
        records.append(rec)
        (REPORT/'runs.json').write_text(json.dumps(records,indent=2))
        timeline(f'Stage A {cfg} {cat} end: {status}')
        if oom:
            if i==3:
                rec['status']=f'did not fit on GTX 1650 4 GB ({backbone}, img {size}, batch {batch})'
                stop=True
                break
            i+=1
            retried=False
            continue
        missing=re.search(r"ModuleNotFoundError: No module named '([^']+)'",text)
        if missing and not retried and left()>60:
            module=missing.group(1).split('.')[0]
            if not re.fullmatch('[A-Za-z0-9_-]+',module): break
            pkg={'cv2':'opencv-python==4.9.0.80','yaml':'pyyaml','PIL':'pillow','sklearn':'scikit-learn','skimage':'scikit-image'}.get(module,module)
            timeline('missing module install '+pkg)
            install=run([PY,'-m','pip','install',pkg],CLONE,ART/'logs'/f'missing_{cat}_{cfg}.log',min(180,left()-30))
            if install['returncode']==0:
                retried=True
                continue
        break
(REPORT/'runs.json').write_text(json.dumps(records,indent=2))
timeline('Stage A complete')
print(json.dumps(records,indent=2))
