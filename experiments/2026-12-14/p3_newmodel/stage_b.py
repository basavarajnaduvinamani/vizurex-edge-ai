import datetime as dt, hashlib, json, pathlib, re, shutil, subprocess
from run_capped import run, now

R=pathlib.Path(__file__).resolve().parent
ROOT=R.parents[2]
A=ROOT/'artifacts/2026-12-14/p3'
PY=r'C:\visurex-ext\venv-p3\Scripts\python.exe'
C=pathlib.Path(r'C:\visurex-ext\INP-Former')
DEADLINE=dt.datetime.fromisoformat('2026-12-14T00:56:01+00:00')
left=lambda:(DEADLINE-dt.datetime.now(dt.timezone.utc)).total_seconds()
state={}
def event(s):
    with (R/'timeline.txt').open('a') as f:f.write(now()+' '+s+'\n')
def save(s):
    state['status']=s
    (R/'stage_b.json').write_text(json.dumps(state,indent=2))
    event('Stage B '+s)
def main():
    state['eligibility_utc']=now();state['remaining_s_at_eligibility']=left()
    if left()<2400:save('not run (time box)');return
    event('Stage B start')
    if C.exists():
        prior=json.loads((R/'stage_b.json').read_text()) if (R/'stage_b.json').exists() else {}
        actual=subprocess.check_output(['git','-C',str(C),'rev-parse','HEAD'],text=True).strip()
        if prior.get('head')!=actual or prior.get('status')!='not run (checkpoint output folder already exists)':
            save('not run (external clone path already exists)');return
        event('Stage B resumed using this task-owned clone; selecting a fresh suffixed results directory')
    else:
        s=run(['git','clone','https://github.com/luow23/INP-Former.git',str(C)],r'C:\visurex-ext',A/'logs/inp_clone.log',min(180,left()-60))
        if s['returncode']!=0:save('not run (clone failed): '+(A/'logs/inp_clone.log').read_text(errors='replace').splitlines()[0]);return
    state['head']=subprocess.check_output(['git','-C',str(C),'rev-parse','HEAD'],text=True).strip()
    (R/'inp_head.txt').write_text(state['head'])
    shutil.copyfile(C/'README.md',R/'inp_readme.txt')
    if (C/'requirements.txt').exists():shutil.copyfile(C/'requirements.txt',R/'inp_requirements.txt')
    save_name='INP-Former-Few-Shot-4_dataset=MVTec-AD_Encoder=dinov2reg_vit_base_14_Resize=448_Crop=392_INP_num=6'
    save_dir=C/'saved_results'
    folder=save_dir/save_name
    if folder.exists():
        version=2
        while (C/f'saved_results_v{version}').exists():version+=1
        save_dir=C/f'saved_results_v{version}'
        folder=save_dir/save_name
        state['output_path_deviation']='Upstream clone contains a stub output folder; fresh --save_dir '+str(save_dir)+' selected to obey no-overwrite rule.'
        with (R/'deviations.txt').open('a') as f:f.write('\n'+state['output_path_deviation']+'\n')
    folder.mkdir(parents=True,exist_ok=False)
    checkpoint=folder/'model.pth'
    s=run([PY,'-m','gdown','15UtpeFveG2azUQmhogoET2HifEyIKSvX','-O',str(checkpoint)],C,A/'logs/inp_checkpoint_download.log',min(600,left()-90))
    if s['returncode']!=0 or not checkpoint.exists():
        lines=(A/'logs/inp_checkpoint_download.log').read_text(errors='replace').splitlines()
        save('not run: checkpoint download failed: '+(lines[0] if lines else 'no output'));return
    state.update(checkpoint_path=str(checkpoint),checkpoint_size_bytes=checkpoint.stat().st_size,checkpoint_sha256=hashlib.file_digest(checkpoint.open('rb'),'sha256').hexdigest())
    src=C/'INP_Former_Few_Shot.py'
    dst=C/'INP_Former_Few_Shot_3cat.py'
    original=src.read_text()
    pattern=r"(if args.dataset == 'MVTec-AD':.*?args.item_list = )\[.*?\]"
    changed,n=re.subn(pattern,lambda m:m[1]+"['bottle', 'metal_nut', 'screw']",original,count=1,flags=re.S)
    if n!=1:save('not run (could not locate unique MVTec category list)');return
    dst.write_text(changed)
    def diff():
        with (R/'inp_former_3cat.diff').open('w') as f:subprocess.run(['git','diff','--no-index',src.name,dst.name],cwd=C,stdout=f,stderr=subprocess.STDOUT)
        (R/'code_edits.txt').write_text('MuSc: no third-party edits. INP-Former copy only: '+str(R/'inp_former_3cat.diff'))
    diff()
    command=[PY,dst.name,'--dataset','MVTec-AD','--data_path',str(ROOT/'data/raw/mvtec_ad'),'--shot','4','--phase','test','--batch_size','1','--save_dir',str(save_dir)]
    event('Stage B checkpoint run start')
    log=A/'logs/inp_former.log'
    s=run(command,C,log,min(1500,left()-45))
    text=log.read_text(errors='replace')
    missing=re.search(r"ModuleNotFoundError: No module named '([^']+)'",text)
    if missing and left()>180:
        module=missing[1].split('.')[0]
        if re.fullmatch('[A-Za-z0-9_-]+',module):
            pkg={'cv2':'opencv-python==4.9.0.80','yaml':'pyyaml','PIL':'pillow','sklearn':'scikit-learn','skimage':'scikit-image'}.get(module,module)
            event('Stage B missing module install '+pkg)
            install=run([PY,'-m','pip','install',pkg],C,A/'logs/inp_missing_module.log',min(180,left()-90))
            if install['returncode']==0:
                log=A/'logs/inp_former_retry.log'
                s=run(command,C,log,min(1500,left()-45))
                text=log.read_text(errors='replace')
    if 'DataLoader worker' in text and ('exited unexpectedly' in text or 'RuntimeError' in text) and left()>90:
        dst.write_text(changed.replace('num_workers=4','num_workers=0'))
        diff()
        log=A/'logs/inp_former_workers0.log'
        s=run(command,C,log,min(1500,left()-45))
        text=log.read_text(errors='replace')
    state.update(log=str(log),run=s)
    target=A/'inp_former'
    target.mkdir(exist_ok=False)
    for p in folder.iterdir():
        if p.is_file() and p.suffix.lower() in ['.txt','.log']:shutil.copyfile(p,target/p.name)
    if 'CUDA out of memory' in text:save('did not fit on GTX 1650 4 GB (ViT-B reg, crop 392, batch 1)')
    elif 'Weights only load failed' in text or 'UnpicklingError' in text:save('not run: checkpoint requires weights_only=False (user decision)')
    elif s['capped']:save('not run (checkpoint test capped)')
    elif s['returncode']==0 and 'I-Auroc:' in text:save('ran')
    else:
        errors=re.findall(r'^(?:[\w.]+Error|[\w.]+Exception):.*$',text,re.M)
        save('failed: '+(errors[0] if errors else 'no parsed metrics'))
    event('Stage B end')
main()
print(json.dumps(state,indent=2))
