import datetime as dt, json, pathlib, platform, subprocess, sys
from run_capped import run, now

R=pathlib.Path(__file__).resolve().parent
ROOT=R.parents[2]
A=ROOT/'artifacts/2026-12-14/p3'
PY=r'C:\visurex-ext\venv-p3\Scripts\python.exe'
deadline=dt.datetime.fromisoformat('2026-12-13T23:51:01+00:00')
left=lambda:(deadline-dt.datetime.now(dt.timezone.utc)).total_seconds()
def event(t):
    with (R/'timeline.txt').open('a') as f:f.write(now()+' '+t+'\n')
if left()<1: raise SystemExit('did not fit: environment install exceeded time box')
s=run([PY,'-m','pip','install','adeval==1.1.0'],r'C:\visurex-ext\MuSc',A/'logs/install_adeval.log',min(180,left()))
event('adeval installation ended: '+str(s['returncode']))
with (R/'pip_freeze.txt').open('w') as f:subprocess.run([PY,'-m','pip','freeze'],stdout=f,check=True)
import torch, torchvision
e=dict(venv=r'C:\visurex-ext\venv-p3',python=sys.version,torch=torch.__version__,torchvision=torchvision.__version__,cuda=torch.version.cuda,cuda_available=torch.cuda.is_available(),gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,cuda_wheel_index='https://download.pytorch.org/whl/cu126',adeval_install_returncode=s['returncode'],ready_utc=now())
(R/'environment.json').write_text(json.dumps(e,indent=2))
print(json.dumps(e,indent=2))
if left()<0:
    event('did not fit: environment install exceeded time box')
    raise SystemExit(1)
if not e['cuda_available']:raise SystemExit('failed: CUDA unavailable')
event('Environment ready')
