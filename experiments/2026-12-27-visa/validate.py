"""Recompute reported outcomes from saved scores; no new model inference."""
import csv
from datetime import datetime, timezone
import importlib.metadata
import json
import math
from pathlib import Path
import platform
import sys

import numpy as np
from sklearn.metrics import roc_auc_score

EXP=Path(__file__).resolve().parent
official=list(csv.DictReader((EXP/'1cls.csv').open(encoding='utf8')))
categories=sorted({r['object'] for r in official})
rows=list(csv.DictReader((EXP/'results.csv').open(encoding='utf8')))
checks=[]
for row in rows:
    category=row['category'];k=int(row['k'])
    split=json.loads((EXP/'splits'/f'{category}.json').read_text(encoding='utf8'))
    pool={r['image'] for r in split['pool']};cal={r['image'] for r in split['calibration']};test={r['image'] for r in split['test']}
    assert pool.isdisjoint(cal) and pool.isdisjoint(test) and cal.isdisjoint(test)
    assert len(pool)+len(cal)==sum(r['object']==category and r['split']=='train' for r in official)
    assert len(test)==sum(r['object']==category and r['split']=='test' for r in official)
    refs=split['references'][str(k)];assert len(refs)==len(set(refs))==k
    assert all(split['pool'][i]['label']=='normal' for i in refs)
    score=np.load(EXP/'scores'/f'{category}_k{k}_seed0.npz')
    values=score['scores'];labels=score['labels'];nc=len(cal)
    assert len(values)==nc+len(test) and len(labels)==len(test)
    assert np.isfinite(values).all()
    expected_labels=np.array([int(r['label']=='anomaly') for r in split['test']])
    assert np.array_equal(labels,expected_labels)
    rank=math.ceil((nc+1)*.97);tau=np.sort(values[:nc])[rank-1] if rank<=nc else float('inf')
    assert float(row['threshold'])==tau and int(row['rank'])==rank
    predicted=values[nc:]>tau
    assert int(predicted[labels==1].sum())==int(row['caught'])
    assert int(predicted[labels==0].sum())==int(row['false_alarms'])
    assert int((labels==1).sum())==int(row['defects']) and int((labels==0).sum())==int(row['good'])
    assert abs(roc_auc_score(labels,values[nc:])-float(row['image_auroc']))<1e-12
    assert float(row['auroc_ci_lower95'])<=float(row['auroc_ci_upper95'])
    assert int(row['seed'])==0 and int(row['calibration_n'])==nc
    assert not any('C:\\Users\\' in value or 'Viraj' in value for value in row.values())
    checks.append(dict(category=category,k=k,passed=True,test_good=int(row['good']),test_defect=int(row['defects']),calibration_n=nc))
completed=sorted({r['category'] for r in rows if sum(t['category']==r['category'] for t in rows)==2})
for category in completed:
    meta=json.loads((EXP.parents[1]/'artifacts/visa-features'/category/'features.json').read_text())
    assert meta['completed']==meta['total']==len(json.loads((EXP/'splits'/f'{category}.json').read_text())['feature_rows'])
    (EXP/'feature_extraction').mkdir(exist_ok=True)
    (EXP/'feature_extraction'/f'{category}.json').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf8')
result=dict(passed=True,n_conditions=len(checks),categories_completed=completed,categories_expected=categories,
            incomplete_categories=[c for c in categories if c not in completed],checks=checks,
            checks_scope='saved-score arithmetic, official-split membership, reference/calibration/test separation, portable CSV; not a new model run',
            at=datetime.now(timezone.utc).isoformat())
(EXP/'validation.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
versions={name:importlib.metadata.version(name) for name in ['torch','torchvision','timm','numpy','scipy','scikit-learn','Pillow']}
(EXP/'environment.json').write_text(json.dumps(dict(python=platform.python_version(),packages=versions,
    platform=platform.platform(),model='DINOv2 ViT-S/14 cached timm pretrained weights; same backbone loader as KSDD2',
    command='python -u -B experiments/2026-12-27-visa/benchmark.py --category CATEGORY'),indent=2)+'\n',encoding='utf8')
report=EXP/'VISA_RESULTS.md'
if 'Memory scope:' not in report.read_text(encoding='utf8'):
    report.write_text(report.read_text(encoding='utf8')+'\nMemory scope: results.csv peak_cuda_bytes is the detector/search phase after releasing the encoder. Encoder extraction peaks and all measured forward times are in feature_extraction/<category>.json. Neither is a whole-app memory measurement.\n',encoding='utf8')
print(json.dumps(result,indent=2))
