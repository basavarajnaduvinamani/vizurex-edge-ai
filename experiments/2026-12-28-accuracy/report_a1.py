"""CPU-only saved-score A1 gate; refuses incomplete/duplicate category-seed grids."""
from pathlib import Path
import csv, json
import numpy as np
from sklearn.metrics import roc_auc_score
import run_phaseA as R

def main():
    directory=R.EXP/'results'
    rows=list(csv.DictReader((directory/'phaseA.csv').open()))
    output=[]
    for k,target in [(8,.925),(16,.938)]:
        cid=f'visa_dinov2_vits14_448_k{k}_Llast_mauto_r45_hub'
        selected=[r for r in rows if r['config_id']==cid and r['subset']=='tune']
        expected={(c,str(s)) for c in R.VISA_CATEGORIES for s in range(3)}
        assert len(selected)==36 and {(r['category'],r['seed']) for r in selected}==expected,'Incomplete A1: no macro/gap claim'
        means=[];arrays={};category=[]
        for cat in R.VISA_CATEGORIES:
            values=[]
            for seed in range(3):
                row=next(r for r in selected if r['category']==cat and r['seed']==str(seed))
                z=np.load(directory/'scores'/cid/f'{cat}_seed{seed}_tune.npz')
                assert abs(roc_auc_score(z['labels'],z['scores'])-float(row['auroc']))<1e-12
                values.append(float(row['auroc']));arrays[cat,seed]=(z['labels'],z['scores'])
            category.append(dict(category=cat,auroc_per_seed=values,mean=float(np.mean(values)),std_ddof1=float(np.std(values,ddof=1))))
        per_seed=[float(np.mean([r['auroc_per_seed'][seed] for r in category])) for seed in range(3)]
        # Fixed-category, image-stratified bootstrap. Identical image draws across reference seeds.
        rng=np.random.default_rng(20261228);boot=[]
        for _ in range(1000):
            scores=[]
            for cat in R.VISA_CATEGORIES:
                y=arrays[cat,0][0];good=np.flatnonzero(~y.astype(bool));bad=np.flatnonzero(y.astype(bool))
                ix=np.r_[rng.choice(good,len(good),replace=True),rng.choice(bad,len(bad),replace=True)]
                scores.extend(roc_auc_score(y[ix],arrays[cat,seed][1][ix]) for seed in range(3))
            boot.append(float(np.mean(scores)))
        macro=float(np.mean(per_seed));gap=100*(macro-target)
        output.append(dict(k=k,categories=12,reference_seeds=[0,1,2],per_seed_macro=per_seed,
            macro_mean=macro,macro_std_ddof1=float(np.std(per_seed,ddof=1)),macro_bootstrap_ci95=np.quantile(boot,[.025,.975]).tolist(),
            target=target,gap_percentage_points=gap,within_one_point=bool(abs(gap)<=1),within_three_points=bool(abs(gap)<=3),per_category=category,
            bootstrap='1000 stratified image resamples within each fixed category, shared across three reference seeds; not new-category or product uncertainty'))
    result=dict(complete=True,rows=72,settings=output,debug_required=not all(x['within_one_point'] for x in output),
        continue_allowed_without_debug=all(x['within_one_point'] for x in output),
        limits='VisA T only. Three deterministic reference slices, not independent test datasets. H was seen in older baseline work; no current H scoring. Image AUROC does not establish frozen-threshold recall/FA or latency readiness.')
    (directory/'A1_SUMMARY.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='settings'},indent=2))
    for r in output:print('A1',r['k'],'macro',r['macro_mean'],'std',r['macro_std_ddof1'],'CI',r['macro_bootstrap_ci95'],'gap_pp',r['gap_percentage_points'])

if __name__=='__main__':main()
