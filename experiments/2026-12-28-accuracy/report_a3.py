"""Summarize the pre-gated higher-resolution arm from saved T scores only."""
import csv,json
import numpy as np
from sklearn.metrics import roc_auc_score
import run_phaseA as R

def main():
    result=R.EXP/'results';plan=json.loads((result/'A3_PLAN.json').read_text())
    rows=list(csv.DictReader((result/'phaseA.csv').open()));k=plan['baseline_k']
    base=f'visa_dinov2_vits14_448_k{k}_Llast_mauto_r45_hub'
    high=f'visa_dinov2_vits14_672_k{k}_Llast_mauto_r45_hub'
    selected=[r for r in rows if r['config_id']==high and r['subset']=='tune']
    expected={(c,str(s)) for c in plan['categories'] for s in range(3)}
    complete=len(selected)==len(expected) and {(r['category'],r['seed']) for r in selected}==expected
    output=[];overrides={}
    for cat in plan['categories']:
        b=[r for r in rows if r['config_id']==base and r['category']==cat and r['subset']=='tune']
        h=[r for r in selected if r['category']==cat]
        assert len(b)==3
        item=dict(category=cat,baseline_mean=float(np.mean([float(r['auroc']) for r in b])),completed_higher_rows=len(h),higher_mean=None,higher_ci95=None)
        if len(h)==3:
            h=sorted(h,key=lambda r:int(r['seed']));values=[float(r['auroc']) for r in h]
            arrays=[]
            for seed in range(3):
                with np.load(result/'scores'/high/f'{cat}_seed{seed}_tune.npz') as z:arrays.append((z['labels'].copy(),z['scores'].copy()))
            y=arrays[0][0];good=np.flatnonzero(y==0);bad=np.flatnonzero(y==1);rng=np.random.default_rng(20261228);boot=[]
            for _ in range(1000):
                ix=np.r_[rng.choice(good,len(good),replace=True),rng.choice(bad,len(bad),replace=True)]
                boot.append(np.mean([roc_auc_score(y[ix],a[1][ix]) for a in arrays]))
            item.update(higher_per_seed=values,higher_mean=float(np.mean(values)),higher_std_ddof1=float(np.std(values,ddof=1)),higher_ci95=np.quantile(boot,[.025,.975]).tolist(),n_unique_images=len(y),n_good=len(good),n_defect=len(bad))
            if complete and item['higher_mean']>item['baseline_mean']:overrides[cat]={'res':672}
        output.append(item)
    policy={'visa':overrides} if overrides else {}
    summary=dict(phase='A3',complete=complete,completed_rows=len(selected),required_rows=len(expected),per_category=output,
        overrides=policy,eligible_for_selection=complete,
        bootstrap='1000 within-label image resamples,seed20261228,shared across three reference slices. Conditional selected T uncertainty,not independent replication or product evidence.',
        limits='Only gated small classes; no all-category672macro. Incomplete A3 arm excluded in full. Resolution overrides apply only to named VisA classes; other datasets stay448. Any policy still requires the100image uncached latency gate.')
    (result/'A3_SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n')
    (result/'A3_OVERRIDES.json').write_text(json.dumps(policy,indent=2)+'\n')
    text='# A3: pre-gated672px T check\n\n'+json.dumps(summary,indent=2)+'\n'
    (R.EXP/'A3.md').write_text(text)
    print(json.dumps(summary,indent=2))

if __name__=='__main__':main()
