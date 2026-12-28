"""CPU-only aggregation of saved frozen scores, with paired image bootstrap."""
import argparse,csv,json
from pathlib import Path
import numpy as np
from sklearn.metrics import roc_auc_score

EXPECTED={'visa':12,'mvtec':15,'ksdd2':1,'mvtec_ad2':8}

def main(root):
    output={}
    for dataset,expected in EXPECTED.items():
        files=sorted((root/dataset).glob('*/result.json'))
        complete=len(files)==expected;categories=[];arrays=[]
        for f in files:
            r=json.loads(f.read_text());assert r['complete']
            m=json.loads((f.parent/'manifest.json').read_text());rows=r['rows']
            records=list(csv.DictReader((f.parent/'scores.csv').open()))
            y=np.array([int(s['label']) for s in records],bool)
            scores=np.array([[float(s[f'score_seed{seed}']) for seed in [0,1,2]] for s in records])
            thresholds=np.array(m['thresholds']);assert scores.shape==(len(y),3)
            categories.append(dict(category=m['category'],n_good=int((~y).sum()),n_defect=int(y.sum()),n_cal=m['n_cal'],
                auroc_mean=float(np.mean([s['auroc'] for s in rows])),auroc_std_ddof1=float(np.std([s['auroc'] for s in rows],ddof=1)),
                recall_mean=float(np.mean([s['recall'] for s in rows])),false_alarm_mean=float(np.mean([s['false_alarm_rate'] for s in rows])),
                oracle_recall_mean=float(np.mean([s['oracle_recall_at_5fa'] for s in rows])),source=str(f),
                per_seed=rows,pixels=json.loads((f.parent/'pixels.json').read_text()) if (f.parent/'pixels.json').exists() else 'NOT MEASURED'))
            arrays.append((y,scores,thresholds,records))
        summary=dict(complete=complete,completed_categories=len(files),required_categories=expected,per_category=categories,
            macro=None,n_unique_test_images=sum(c['n_good']+c['n_defect'] for c in categories),
            interpretation='Three reference models evaluate identical images; no3xsamplecount. Fixed public datasets,not partner parts. MVTecAD/KSDD2 DEVELOPMENT; VisAH seen by earlier baseline version. ORACLE is test-set chosen.')
        if complete:
            per_seed=[float(np.mean([c['per_seed'][seed]['auroc'] for c in categories])) for seed in range(3)]
            rng=np.random.default_rng(20261228);boot=[]
            for _ in range(1000):
                aucs=[]
                for y,scores,thresholds,records in arrays:
                    if dataset=='mvtec_ad2':
                        clusters={}
                        for i,r in enumerate(records):clusters.setdefault((int(r['label']),Path(r['key']).stem.split('_',1)[0]),[]).append(i)
                        good=[v for (label,_),v in clusters.items() if not label];bad=[v for (label,_),v in clusters.items() if label]
                        ix=np.concatenate([good[i] for i in rng.integers(0,len(good),len(good))]+[bad[i] for i in rng.integers(0,len(bad),len(bad))])
                    else:
                        good=np.flatnonzero(~y);bad=np.flatnonzero(y);ix=np.r_[rng.choice(good,len(good),True),rng.choice(bad,len(bad),True)]
                    aucs.extend(roc_auc_score(y[ix],scores[ix,j]) for j in range(3))
                boot.append(float(np.mean(aucs)))
            summary['macro']=dict(image_auroc_per_seed=per_seed,image_auroc_mean=float(np.mean(per_seed)),image_auroc_std_ddof1=float(np.std(per_seed,ddof=1)),
                image_auroc_ci95=np.quantile(boot,[.025,.975]).tolist(),recall_mean=float(np.mean([c['recall_mean'] for c in categories])),
                false_alarm_mean=float(np.mean([c['false_alarm_mean'] for c in categories])),oracle_recall_mean=float(np.mean([c['oracle_recall_mean'] for c in categories])),
                bootstrap='1000 within-label draws shared across reference seeds,seed20261228,fixed categories; AD2 filename-prefix clusters retain lighting views. Conditional image/part uncertainty,not unseen-category or product uncertainty.')
        output[dataset]=summary
    target=root/'SUMMARY.json'
    if target.exists():raise RuntimeError('Preserve existing summary; use a new explicitly named report')
    target.write_text(json.dumps(output,indent=2)+'\n');print(target)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);main(p.parse_args().root)
