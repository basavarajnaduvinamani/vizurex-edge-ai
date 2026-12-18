import datetime,json,os,shutil,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]; EXP=Path(__file__).parent; OUT=ROOT/'artifacts/2026-12-14/p2'
if OUT.exists():raise FileExistsError('p2 output already exists')
OUT.mkdir(parents=True);begin=time.monotonic()
hf=OUT/'cache/hf/hub';hf.mkdir(parents=True)
shutil.copytree(ROOT/'artifacts/2026-12-14/p1_gpu_v2/hf_cache/hub/models--timm--vit_small_patch14_dinov2.lvd142m',hf/'models--timm--vit_small_patch14_dinov2.lvd142m')
for key,rel in [('HF_HOME','cache/hf'),('TORCH_HOME','cache/torch'),('MPLCONFIGDIR','cache/matplotlib'),('TEMP','cache/tmp'),('TMP','cache/tmp')]:
    path=OUT/rel;path.mkdir(parents=True,exist_ok=True);os.environ[key]=str(path)
os.environ.update(PYTHONDONTWRITEBYTECODE='1',HF_HUB_OFFLINE='1',HF_HUB_DISABLE_SYMLINKS_WARNING='1',PYTHONUNBUFFERED='1',MPLBACKEND='Agg')
order=[('r224','screw'),('r448','screw'),('r448','metal_nut'),('r448','bottle'),('r224','metal_nut'),('r224','bottle')]
summary={'start':datetime.datetime.now(datetime.timezone.utc).isoformat(),'python':sys.executable,'out':str(OUT),'cache':str(hf),'timing_contamination':'not independently determined; process query denied','runs':[]}
for tag,cat in order:
    if 6000-(time.monotonic()-begin)<1200:
        summary['stop_reason']='Not starting new invocation: fewer than 1200 seconds remain';break
    resize,size=(256,224) if tag=='r224' else (512,448)
    cmd=[sys.executable,'-B',str(EXP/'run_capped.py'),'--cap-seconds','1200','--log',str(OUT/f'logs/{tag}_{cat}.log'),'--status',str(OUT/f'logs/{tag}_{cat}.status.json'),'--',sys.executable,'-B','scripts/run_fewshot.py','--data-root','data/raw/mvtec_ad','--categories',cat,'--methods','dinov2_vits14','dinov2_vits14_masked','--shots','8','--seeds','0','1','2','--resize',str(resize),'--imagesize',str(size),'--threads','4','--output',str(OUT/tag/cat)]
    print('RUN',tag,cat,flush=True)
    result=subprocess.run(cmd,cwd=ROOT)
    summary['runs'].append({'tag':tag,'category':cat,'exit_code':result.returncode})
    if result.returncode:
        summary['stop_reason']='Stop rule: invocation failed or reached cap';break
summary['wall_seconds']=time.monotonic()-begin
(EXP/'orchestration.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary),flush=True)
