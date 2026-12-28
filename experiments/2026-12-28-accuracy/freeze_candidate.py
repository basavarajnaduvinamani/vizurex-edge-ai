"""One100-image uncached T latency gate; writes freeze only on150ms p95 pass.

Reference enrollment and calibration are normal-only setup, excluded from latency.
No H, MVTec, KSDD2 or AD2 scoring occurs here.
"""
import argparse, csv, hashlib, json, os, subprocess, time
from pathlib import Path
import numpy as np
import torch
from threadpoolctl import threadpool_limits
import run_phaseA as R
import frozen_eval as F

def reused_gate(path,cid,bar):
    if path.name!='latency100_'+cid+'.json':raise RuntimeError('Saved gate belongs to another candidate')
    raw=path.read_bytes();r=json.loads(raw)
    if r.get('n')!=100 or len(r.get('cases',[]))!=100:raise RuntimeError('Saved gate incomplete')
    values=np.array([row['ms'] for row in r['cases']])
    if not np.isfinite(values).all() or not np.allclose(np.percentile(values,[50,95]),[r['p50_ms'],r['p95_ms']],rtol=0,atol=1e-8):raise RuntimeError('Saved gate timing mismatch')
    r=dict(r,bar_ms=bar,pass_latency=bool(r['p50_ms']<=bar and r['p95_ms']<=bar),
        original_gate=str(path.relative_to(R.ROOT)),original_gate_sha256=hashlib.sha256(raw).hexdigest(),
        original_bar_ms=r['bar_ms'],original_pass_latency=r['pass_latency'],measurement_reused=True,
        owner_decision='latency bar changed by owner before freeze, from 150 to 1000 ms')
    return r

def main(a):
    target=R.EXP/'CONFIG.json'
    if target.exists():raise RuntimeError('Preserve existing freeze; new version needs explicit separate path/task')
    k='full' if a.k=='full' else int(a.k)
    a.selection_report=a.selection_report.resolve()
    overrides=json.loads(a.overrides.read_text()) if a.overrides else {}
    if set(overrides)-{'visa'}:raise RuntimeError('Only T-selected VisA overrides allowed')
    for cat,value in overrides.get('visa',{}).items():
        if cat not in ['macaroni2','pcb1','pcb2','pcb3','pcb4','capsules'] or value!={'res':672}:raise RuntimeError('Override outside pre-declared A3 arm')
    if not a.selection_report.is_file():raise FileNotFoundError(a.selection_report)
    a.selection_report.relative_to(R.ROOT)
    ident=R.config_id(argparse.Namespace(dataset='visa',backbone=a.backbone,res=a.res,layers=a.layers,mask='auto',rot=a.rot,fp16=a.fp16,weights='hub',coreset=a.coreset),k)
    selected=[r for r in csv.DictReader((R.EXP/'results/phaseA.csv').open()) if r['config_id']==ident and r['subset']=='tune']
    if len(selected)!=36 or {(r['category'],r['seed']) for r in selected}!={(c,str(seed)) for c in R.VISA_CATEGORIES for seed in range(3)}:raise RuntimeError('Freeze requires complete12category3seedTgrid; no partial-arm selection')
    if overrides:
        for cat in overrides['visa']:
            variant=argparse.Namespace(dataset='visa',backbone=a.backbone,res=672,layers=a.layers,mask='auto',rot=a.rot,fp16=a.fp16,weights='hub',coreset=a.coreset)
            higher=[r for r in csv.DictReader((R.EXP/'results/phaseA.csv').open()) if r['config_id']==R.config_id(variant,k) and r['category']==cat and r['subset']=='tune']
            original=[r for r in selected if r['category']==cat]
            if len(higher)!=3 or {r['seed'] for r in higher}!={'0','1','2'}:raise RuntimeError('Incomplete A3 override')
            if np.mean([float(r['auroc']) for r in original])>=.95 or np.mean([float(r['auroc']) for r in higher])<=np.mean([float(r['auroc']) for r in original]):raise RuntimeError('A3 gate/improvement not met')
            selected=[r for r in selected if r['category']!=cat]+higher
    cid=f'{a.backbone}_{a.res}_k{k}_{a.layers}_r{a.rot}_fp16{a.fp16}'+('_policy'+hashlib.sha256(json.dumps(overrides,sort_keys=True).encode()).hexdigest()[:8] if overrides else '')
    bar=getattr(a,'latency_bar_ms',150)
    if getattr(a,'reuse_gate',None):
        if bar!=1000 or not (R.EXP/'OWNER_DECISION.json').is_file():raise RuntimeError('Owner decision required before reused1000ms gate')
        report=reused_gate(a.reuse_gate,cid,bar)
        result_path=R.EXP/'results/gates'/('latency100_'+cid+'_owner1000.json')
        if result_path.exists():raise RuntimeError('Preserve existing owner gate receipt')
        result_path.write_text(json.dumps(report,indent=2)+'\n')
        p50=report['p50_ms'];p95=report['p95_ms']
    else:
        if bar!=150:raise RuntimeError('Owner requested saved gate reuse,not new measurements')
        result_path=R.EXP/'results/gates'/('latency100_'+cid+'.json')
        attempt_path=result_path.with_suffix('.attempt.json')
        if result_path.exists() or attempt_path.exists():raise RuntimeError('Preserve the first latency gate; do not rerun for a better time')
        result_path.parent.mkdir(parents=True,exist_ok=True)
        attempt_path.write_text(json.dumps(dict(started_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),candidate=cid,timebox_seconds=900))+'\n')
        os.environ['VISUREX_PHASE_DEADLINE_EPOCH']=str(time.time()+900)
        partial=result_path.with_suffix('.cases.jsonl')
        split=json.loads((R.EXP/'splits/visa_split.json').read_text(encoding='utf-8'))
        threadpool_limits(4);torch.set_num_threads(4);torch.manual_seed(0);R.cv2.setNumThreads(4)
        model=R.Backbone(a.backbone,a.res,a.layers,'hub',a.fp16,'cuda');models={a.res:model}
        rng=np.random.default_rng(20261228);latencies=[];cases=[];taus={}
        for ci,cat in enumerate(R.VISA_CATEGORIES):
            res=overrides.get('visa',{}).get(cat,{}).get('res',a.res)
            if res not in models:models[res]=R.Backbone(a.backbone,res,a.layers,'hub',a.fp16,'cuda')
            model=models[res]
            train,_,test=R.load_visa(a.data_root,cat,split,'tune');refs,cal=R.reference_and_calibration(train,k,0)
            bank=R.build_bank(model,refs,R.rotation_angles(a.rot),a.coreset if k=='full' else 0,'cuda',0,a.fp16)
            masking=R.use_mask(argparse.Namespace(mask='auto'),'visa',cat)
            cal_scores,_,_,_=R.score_items(model,cal,bank,masking,False,0,torch.cuda.synchronize)
            taus[cat]=R.threshold_from_normals(cal_scores,96)
            # 4normal+4defect each category; first2 categories add one per label =100.
            chosen=[]
            for label_value in [0,1]:
                eligible=[it for it in test if it.label==label_value];n=5 if ci<2 else 4
                chosen.extend(eligible[i] for i in rng.choice(len(eligible),n,replace=False))
            for _ in range(3):model(R.read_rgb(refs[0].path))
            torch.cuda.synchronize()
            for it in chosen:
                if time.time()>float(os.environ['VISUREX_PHASE_DEADLINE_EPOCH']):raise TimeoutError('Freeze latency gate exceeded15minute limit; preserve partial cases,no freeze')
                score,_,ms=F.score_groups(model,[bank],it,masking)
                latencies.append(ms);cases.append(dict(category=cat,key=it.key,ms=ms,score=float(score[0]),threshold=taus[cat]))
                with partial.open('a',encoding='utf-8') as f:f.write(json.dumps(cases[-1])+'\n')
            print('LATENCY100',cat,len(latencies),flush=True)
            del bank;torch.cuda.empty_cache()
        assert len(latencies)==100
        v=np.array(latencies);blocks=np.arange(100).reshape(20,5);boot=[];rng=np.random.default_rng(20261228)
        for _ in range(1000):boot.append(np.percentile(v[blocks[rng.integers(0,20,20)].ravel()],[50,95]))
        boot=np.array(boot);p50=float(np.percentile(v,50));p95=float(np.percentile(v,95))
        report=dict(n=100,cases=cases,p50_ms=p50,p95_ms=p95,p50_ci95=np.quantile(boot[:,0],[.025,.975]).tolist(),p95_ci95=np.quantile(boot[:,1],[.025,.975]).tolist(),
            pass_latency=bool(p50<=150 and p95<=150),bar_ms=150,reference_seed=0,peak_cuda_bytes=torch.cuda.max_memory_allocated(),vram_scope='Entire gate including enrollment and resident resolution models',
            bootstrap='1000 length5-block resamples,seed20261228; conditional single-laptop timing',
            scope='Original uncached Python decode/resize/encoder/PCA/search for one warm reference bank. Enrollment excluded; no camera,Bluetooth,network,browser or real-device claim.',
            source_selection_report=str(a.selection_report),finished_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()))
        result_path.parent.mkdir(parents=True,exist_ok=True);result_path.write_text(json.dumps(report,indent=2)+'\n')
    if not report['pass_latency']:
        print('LATENCY FAIL; CONFIG NOT WRITTEN',p50,p95,flush=True);return
    source=Path(os.environ['VISUREX_DINOV2_SOURCE']);revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=source,text=True).strip()
    weight=Path(os.environ['TORCH_HOME'])/'hub/checkpoints'/(a.backbone+'_pretrain.pth');h=hashlib.sha256()
    with weight.open('rb') as f:
        for b in iter(lambda:f.read(8*1024**2),b''):h.update(b)
    cfg=dict(version='v1',backbone=a.backbone,res=a.res,k=k,layers=a.layers,rot=a.rot,fp16=a.fp16,coreset=a.coreset if k=='full' else 0,
        pct=96.,mask='auto',weights='hub',overrides=overrides,seeds=[0,1,2],product_reference_seed=0,pixel_side=256,visa_calibration_reuse=True,
        dinov2_source_commit=revision,weight_sha256=h.hexdigest(),torch_version=torch.__version__,
        code_sha256={name:F.canonical_sha(R.EXP/name) for name in ['run_phaseA.py','run_cached.py','frozen_eval.py','pixel_metrics.py','freeze_candidate.py']},
        selection_report=str(a.selection_report.relative_to(R.ROOT)),selection_report_sha256=F.canonical_sha(a.selection_report),
        latency_source=str(result_path.relative_to(R.ROOT)),latency_n=100,p95_ms=p95,latency_bar_ms=bar,
        owner_decision=report.get('owner_decision'),owner_decision_sha256=F.canonical_sha(R.EXP/'OWNER_DECISION.json') if bar==1000 else None,
        calibration='Held-out train normals excluding first48 refs,20% of remaining RNG0; AD2official validation;96thpercentile linear,strictgreater.',
        interpretation='Research candidate freeze,not product approval. Operational90%recall/5%FA bar remains to be evaluated. H seen in older baselines; current H not used for selection.')
    target.write_bytes((json.dumps(cfg,indent=2)+'\n').encode());digest=hashlib.sha256(target.read_bytes()).hexdigest();target.with_suffix('.sha256').write_text(digest+'\n')
    (R.EXP/'PREDICTIONS.md').write_text('# Frozen expectations before H/B\n\nThis is a prediction record,not measured H/B results. Cross-dataset numeric predictions are UNKNOWN unless a matching published comparator is explicitly listed below; these are not calibrated forecasts. VisA H expectation is the selected T performance with selection optimism; H was globally seen by older baselines. Selection report: '+str(a.selection_report)+'\n\nPre-registered point bar percategory: recall>=90% at the frozen normal-only threshold AND FA<=5%; report95%CP lower/upper bounds and n. Oracle recall at<=5%FA is test-selected and separate. No pooled product claim below300defects; AD2 repeated lighting views are not independent parts. Screw and macaroni2 are shown even if they miss. No retuning on H/MVTec/KSDD2/AD2; any new model choice needs a newversion and freeze. Private-test submission not authorized.\n',encoding='utf-8')
    prior=(.983 if k==16 else .980) if a.backbone=='dinov2_vits14' and a.res==448 and a.layers=='last' and a.rot==45 and not a.fp16 and k in (8,16) else 'UNKNOWN'
    macros=[float(np.mean([float(r['auroc']) for r in selected if r['seed']==str(seed)])) for seed in range(3)]
    macaroni=[float(r['recall']) for r in selected if r['category']=='macaroni2']
    with (R.EXP/'PREDICTIONS.md').open('a',encoding='utf-8') as f:
        f.write('\n## Explicit prospective fields\n- MVTec AD expected macro AUROC: '+str(prior)+' (published AnomalyDINO448 matching-setting comparator,not a measured result; UNKNOWN for other settings). Source: https://github.com/dammsi/AnomalyDINO atdd35b0f1f6ff6146d196fe4efd3457a58ebcb1e0 .\n- KSDD2 expected macro AUROC: UNKNOWN; no defensible transfer forecast from VisA.\n- AD2 expected macro AUROC: UNKNOWN; new benchmark/version.\n- VisA H macro point prior: '+str(float(np.mean(macros)))+' from selected T results,with selection optimism.\n- Macaroni2 H recall point prior: '+str(float(np.mean(macaroni)))+' from selected T results,not measured H.\n- Screw recall: UNKNOWN; keep original screw MISS visible.\n')
    if bar==1000:
        with (R.EXP/'PREDICTIONS.md').open('a',encoding='utf-8') as f:f.write('\nLatency decision: latency bar changed by owner before freeze, from 150 to 1000 ms. Existing100-image uncached timing reused; no timing rerun. Source: OWNER_DECISION.json and '+str(result_path.relative_to(R.ROOT))+'\n')
    print('FREEZE WRITTEN, MUST COMMIT BEFORE EVALUATION',digest,p50,p95,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--reuse-gate',type=Path);p.add_argument('--latency-bar-ms',type=float,choices=[150,1000],default=150);p.add_argument('--data-root',type=Path,required=True);p.add_argument('--overrides',type=Path);p.add_argument('--selection-report',type=Path,required=True);p.add_argument('--backbone',default='dinov2_vits14');p.add_argument('--res',type=int,default=448);p.add_argument('--k',default='16');p.add_argument('--layers',default='last');p.add_argument('--rot',type=int,default=45);p.add_argument('--coreset',type=float,default=.1);p.add_argument('--fp16',action='store_true');main(p.parse_args())
