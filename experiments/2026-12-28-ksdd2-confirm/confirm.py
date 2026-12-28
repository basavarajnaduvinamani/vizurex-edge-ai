"""Single locked confirmation. No fit, calibration, model selection or rescore."""
import faulthandler
faulthandler.enable()
faulthandler.dump_traceback_later(60, repeat=True)
print("START imports",flush=True)
from pathlib import Path
import argparse, csv, hashlib, importlib.util, json, subprocess, sys, time
from datetime import datetime, timezone
import numpy as np
import torch
from scipy.stats import beta
from sklearn.metrics import roc_auc_score

HERE = Path(__file__).resolve().parent
PREREG = 'da5814505e7e63032a49da3a6cde902f3d6f9158'

def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024), b''): h.update(b)
    return h.hexdigest()

def save(p,v):
    p.write_text(json.dumps(v,indent=2)+'\n',encoding='utf-8')

def main(a):
    print('AUDIT start',flush=True)
    old=a.previous/'experiments/2026-12-27-ksdd2'
    spec=importlib.util.spec_from_file_location('locked_ksdd2',old/'benchmark.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    split=json.loads((old/'split.json').read_text())
    inventory=list(csv.DictReader((old/'dataset_files.csv').open()))
    positives=[r for r in inventory if r['file'].startswith('train/') and r['defective']=='1']
    negatives=[r for r in split['test'] if r['defective']=='0']
    scored=split['pool']+split['calibration']+split['test']
    ids={r['file'] for r in scored};posids={r['file'] for r in positives}
    assert len(positives)==246 and len(negatives)==894 and len(scored)==3089
    assert not ids&posids, 'STOP: train defects present in previous inference manifest'
    previous=[]
    for p in sorted((old/'scores').glob('*.npz')):
        z=np.load(p)
        assert z['scores'].shape==(1421,) and np.array_equal(z['labels'],[int(r['defective']) for r in split['test']])
        previous.append(dict(file=str(p.relative_to(a.previous)),sha256=digest(p),scores_n=1421))
    assert len(previous)==12
    code=(old/'benchmark.py').read_text()
    assert "rows = split['pool'] + split['calibration'] + split['test']" in code
    assert "r['defective'] == '0'" in code
    print('AUDIT conditions verified; hashing raw manifests',flush=True)
    hashes={digest(a.data/r['file']) for r in scored}
    assert not any(digest(a.data/r['file']) in hashes for r in positives), 'STOP: identical bytes were scored earlier'
    original=json.loads((old/'rows/kfull_seed0.json').read_text())
    tau=original['threshold'];assert tau==0.1464163213968277
    bank=a.cache/'bank_kfull_seed0.npy'
    audit=dict(verified_utc=datetime.now(timezone.utc).isoformat(),prereg_commit=PREREG,
        audit_scope='Available saved twelve conditions, exact split and extraction/scoring code; not a claim about unavailable external work',
        train_defect_count=246,previous_extraction_n=3089,previous_conditions=previous,
        train_defect_id_overlap=0,train_defect_byte_overlap=0,
        split_sha256=digest(old/'split.json'),scoring_code_sha256=digest(old/'benchmark.py'),bank_sha256=digest(bank))
    save(HERE/'eligibility_audit.json',audit)
    if a.audit_only: print('AUDIT PASS',flush=True);return
    assert not (HERE/'result.json').exists(), 'STOP: completed run exists; no rerun allowed'
    torch.set_num_threads(4);torch.manual_seed(0)
    detector=mod.KShotPatchNN(mod.DetectorConfig(metric='cosine',aggregation='mean_top'),0,device='cuda')
    memory=np.load(bank);assert memory.shape==(170803,384)
    detector.grid=(32,32);detector.memory_size=len(memory)
    detector._device_bank=torch.as_tensor(memory,device='cuda')
    model=mod.DinoV2Backbone(image_size=448,device=torch.device('cuda'))
    progress=HERE/'positive_scores.jsonl'
    done=[json.loads(s) for s in progress.read_text().splitlines()] if progress.exists() else []
    assert [r['image_id'] for r in done]==[r['file'] for r in positives[:len(done)]]
    started=time.perf_counter()
    # First ten new images are the smoke check, retained as the actual run; never rescored.
    with progress.open('a',encoding='utf-8') as f:
        for i,r in enumerate(positives[len(done):],len(done)):
            tokens,grid=model.embed(mod.tensor(a.data/r['file']))
            assert grid==(32,32) and tokens.shape==(1,1024,384) and np.isfinite(tokens).all()
            score=float(detector.predict(tokens)[0][0]);assert np.isfinite(score)
            row=dict(image_id=r['file'],label=1,score=score,flagged=int(score>tau),source='new once-only inference')
            f.write(json.dumps(row)+'\n');f.flush();done.append(row)
            if (i+1)%10==0 or i==245: print('CONFIRM',i+1,246,flush=True)
    z=np.load(old/'scores/kfull_seed0.npz');test_scores=z['scores'][417:]
    normal=[dict(image_id=r['file'],label=0,score=float(s),flagged=int(s>tau),source='reused previously scored normal') for r,s in zip(split['test'],test_scores) if r['defective']=='0']
    assert len(normal)==894 and sum(r['flagged'] for r in normal)==18
    allrows=done+normal
    with (HERE/'scores.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=['image_id','label','score','flagged','source']);w.writeheader();w.writerows(allrows)
    caught=sum(r['flagged'] for r in done);fa=sum(r['flagged'] for r in normal)
    lb=float(beta.ppf(.05,caught,246-caught+1)) if caught else 0.
    ub=float(beta.ppf(.95,fa+1,894-fa)) if fa<894 else 1.
    y=np.array([r['label'] for r in allrows]);s=np.array([r['score'] for r in allrows])
    result=dict(caught=caught,n=246,recall=caught/246,lb95=lb,fa=fa,n_good=894,ub95=ub,
        threshold=tau,prereg_commit=PREREG,seed=0,k='full',bank_sha256=digest(bank),
        image_auroc_secondary=float(roc_auc_score(y,s)),auroc_ci=mod.bootstrap(y,s),
        elapsed_seconds=time.perf_counter()-started,device=torch.cuda.get_device_name(0),
        completed_utc=datetime.now(timezone.utc).isoformat(),command=subprocess.list2cmdline(sys.argv),
        execution_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=HERE,text=True).strip(),
        negatives='Reused 894 official test normals from saved full seed0 scores; not fresh',
        limitations='Public non-commercial data, not partner parts. Images treated independent; bar fixed by prereg. Screw MISS remains.')
    result['pass']=bool(lb>=.70 and ub<=.05)
    save(HERE/'result.json',result)
    status='PASS' if result['pass'] else 'MISS'
    (HERE/'CONFIRM.md').write_text(f'# {status}: pre-registered KolektorSDD2 check\n\n{caught}/246 never-scored train defects caught; one-sided95% CP lower bound {lb}. {fa}/894 good flagged; one-sided95% CP upper bound {ub}. Normal images were seen earlier and their saved scores reused. Public data, not partner parts.\n\nSecondary image AUROC {result["image_auroc_secondary"]}, 1000-draw stratified bootstrap95% CI {result["auroc_ci"]}. No refit, tuning, seed fallback or rerun. Prereg {PREREG}. Eligibility audit saved before inference; original code and split hashes recorded. First10 finite checks retained within the actual run.\n\nScrew MISS stays visible. This does not establish partner-part performance.\n',encoding='utf-8')
    print(json.dumps(result,indent=2),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--previous',type=Path,required=True);p.add_argument('--data',type=Path,required=True);p.add_argument('--cache',type=Path,required=True);p.add_argument('--audit-only',action='store_true');main(p.parse_args())
