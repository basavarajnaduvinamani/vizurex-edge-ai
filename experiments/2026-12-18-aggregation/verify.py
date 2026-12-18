"""Final data-integrity gate; no model execution or edits to prior results."""
import csv, hashlib, json, math, statistics
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PRIVATE=ROOT/'artifacts/2026-12-18-aggregation'
metrics=['image_auroc','defect_recall','false_alarm_rate']

def read_csv(path):
    with path.open(newline='',encoding='utf-8') as f:return list(csv.DictReader(f))

summary=read_csv(HERE/'results.csv');seeds=read_csv(HERE/'per_seed.csv')
checks=json.loads((HERE/'parity_checks.json').read_text())
assert len(summary)==64 and len(seeds)==180 and len(checks)==90
assert len({(r['category'],r['method'],r['variant'],r['seed']) for r in seeds})==180
for row in summary:
    selected=[r for r in seeds if r['method']==row['method'] and r['variant']==row['variant']
              and (row['category']=='MACRO' or r['category']==row['category'])]
    assert len(selected)==(45 if row['category']=='MACRO' else 3)
    for key in metrics:
        assert math.isclose(float(row[key]),statistics.mean(float(r[key]) for r in selected),abs_tol=1e-14)
    assert int(row['n_seeds'])==3
for r in checks:
    assert r['original_decision_parity']
    assert r['original_test_max_abs_delta']<=5e-6 and r['original_calibration_max_abs_delta']<=5e-6
    assert r['k']==8 and r['seed'] in [0,1,2] and len(r['references'])==8
    assert r['top_T']==max(1,math.ceil(.01*r['patch_count']))
    expected='mean_top' if r['method']=='patchcore_wrn50' else 'max'
    assert r['new_config']['aggregation']==expected
    assert r['new_config']['metric']==r['original_config']['metric']
    p=PRIVATE/'full'/r['category']/r['method']/f"seed{r['seed']}_predictions.json"
    prediction=json.loads(p.read_text())
    labels=prediction['labels'];scores=prediction['changed_scores'];threshold=prediction['threshold_changed']
    assert len(scores)==len(labels)
    decisions=[s>=threshold for s in scores]
    tp=sum(y==1 and d for y,d in zip(labels,decisions));fp=sum(y==0 and d for y,d in zip(labels,decisions))
    tn=sum(y==0 and not d for y,d in zip(labels,decisions));fn=sum(y==1 and not d for y,d in zip(labels,decisions))
    assert [tp,fp,tn,fn]==[r['changed'][k] for k in ['tp','fp','tn','fn']]
    cal=sorted(prediction['calibration_changed']);x=(len(cal)-1)*.99;i=math.floor(x)
    expected_threshold=cal[i]+(cal[math.ceil(x)]-cal[i])*(x-i)
    assert math.isclose(threshold,expected_threshold,abs_tol=1e-12)
metadata=json.loads((HERE/'run_metadata.json').read_text())
for relative,expected in metadata['provenance']['source_hashes'].items():
    h=hashlib.sha256()
    with (ROOT/relative).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    assert h.hexdigest()==expected,relative
result=dict(passed=True,summary_rows=64,seed_rows=180,original_configurations_reproduced=90,
            changed_configurations=90,original_source_hashes_unchanged=True,
            max_original_test_score_delta=max(r['original_test_max_abs_delta'] for r in checks),
            max_original_calibration_delta=max(r['original_calibration_max_abs_delta'] for r in checks))
print(json.dumps(result,indent=2))
with (HERE/'verification.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
