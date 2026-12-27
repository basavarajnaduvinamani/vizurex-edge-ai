"""Copy saved baseline/KSDD scores; explicitly reconstruct the frozen old448 recipe."""
import argparse
import csv
from datetime import datetime,timezone
import json
import math
from pathlib import Path
import subprocess
import sys
import numpy as np
from scipy.stats import beta
import torch

ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'src'))
from visurex_fewshot import data
from visurex_fewshot.detector import DetectorConfig,KShotPatchNN

def write_csv(name,rows):
    with (OUT/name).open('w',newline='',encoding='utf8') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)

def types(rows):
    result=[]
    for model,seed,kind in sorted({(r['model'],r['seed'],r['defect_type']) for r in rows if r['label']}):
        group=[r for r in rows if (r['model'],r['seed'],r['defect_type'])==(model,seed,kind)]
        n=len(group);caught=sum(r['predicted'] for r in group)
        result.append(dict(model=model,seed=seed,defect_type=kind,caught=caught,n=n,recall=caught/n,
            recall_ci95_lower=float(beta.ppf(.025,caught,n-caught+1)) if caught else 0.,
            recall_ci95_upper=float(beta.ppf(.975,caught+1,n-caught)) if caught<n else 1.,
            provenance=group[0]['provenance']))
    return result

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--workspace',type=Path,required=True);parser.add_argument('--ksdd',type=Path,required=True)
    args=parser.parse_args();torch.set_num_threads(4)
    workspace=args.workspace
    train=sorted((workspace/'data/raw/mvtec_ad/screw/train/good').glob('*.png'))
    test=sorted((workspace/'data/raw/mvtec_ad/screw/test').glob('*/*.png'))
    labels=np.array([p.parent.name!='good' for p in test])
    assert len(train)==320 and len(test)==160 and labels.sum()==119
    cache=workspace/'artifacts/2026-12-27-push'
    normal=np.load(cache/'confirm-train-448.npy',mmap_mode='r')
    query=np.load(cache/'confirm-test-448.npy',mmap_mode='r')
    known=np.load(cache/'confirm-448-16-0-scores.npz')
    assert np.array_equal(known['labels'],labels)
    assert normal.shape==(320,1024,384) and query.shape==(160,1024,384)
    exploratory=[];controls=[]
    for seed in range(3):
        indices=data.select_shots(len(train),16,seed)
        remaining=[i for i in range(320) if i not in indices]
        detector=KShotPatchNN(DetectorConfig(metric='cosine',aggregation='mean_top'),device='cuda')
        detector.fit(np.asarray(normal[indices]),(32,32))
        calibration=np.array([detector.predict(normal[i:i+1])[0][0] for i in remaining])
        rank=math.ceil((len(calibration)+1)*.97);tau=float(np.sort(calibration)[rank-1])
        values=np.array([detector.predict(query[i:i+1])[0][0] for i in range(160)])
        if seed==0:
            pack=ROOT/'app/visurex_app/static/demo/mvtec_screw'
            for file in sorted(pack.glob('*.json')):
                record=json.loads(file.read_text())
                if 'image_score' not in record:continue
                index=next(i for i,p in enumerate(test) if p.as_posix().endswith(record['file'].split('mvtec_ad/')[1]))
                delta=abs(float(values[index])-record['image_score'])
                assert delta<=1e-5 and abs(tau-record['threshold'])<=1e-5
                controls.append(dict(sample=file.stem,abs_diff=delta,threshold_diff=abs(tau-record['threshold'])))
        np.savez_compressed(OUT/f'exploratory_448_seed{seed}_scores.npz',test=values,calibration=calibration,labels=labels,threshold=tau)
        for path,label,score in zip(test,labels,values):
            exploratory.append(dict(dataset='MVTec AD screw',model='exploratory_448_k16',seed=seed,
                image=path.relative_to(workspace/'data/raw/mvtec_ad/screw/test').as_posix(),defect_type=path.parent.name,
                label=int(label),score=float(score),threshold=tau,predicted=int(score>tau),
                provenance='reconstructed_from_saved_448_feature_cache_2026-12-27'))
        print('EXPLORATORY_RECONSTRUCTED',seed,tau,flush=True)
    published=[]
    for seed in range(3):
        source=workspace/f'artifacts/sprint-2026-11-01/breadth/screw/predictions/screw__dinov2_vits14__k8__seed{seed}.csv'
        records=list(csv.DictReader(source.open()))
        assert len(records)==160
        for r in records:
            published.append(dict(dataset='MVTec AD screw',model='published_224_k8',seed=seed,image=r['image'],
                defect_type=r['image'].split('/')[0],label=int(r['label']),score=float(r['score']),threshold=float(r['threshold']),
                predicted=int(r['predicted']),provenance='copied_original_S2_saved_predictions'))
    split=json.loads((args.ksdd/'split.json').read_text())
    recorded=np.load(args.ksdd/'scores/kfull_seed1.npz');values=recorded['scores'][417:];y=recorded['labels']
    result=json.loads((args.ksdd/'rows/kfull_seed1.json').read_text());tau=result['threshold']
    ksdd=[dict(dataset='KolektorSDD2',model='full_pool_448',seed=1,image=r['file'],defect_type='defect' if label else 'good',
               label=int(label),score=float(score),threshold=tau,predicted=int(score>tau),provenance='copied_saved_KSDD2_full_seed1')
          for r,label,score in zip(split['test'],y,values)]
    assert len(ksdd)==1004 and sum(r['label'] for r in ksdd)==110
    write_csv('screw_exploratory_scores.csv',exploratory);write_csv('screw_published_scores.csv',published)
    write_csv('ksdd2_scores.csv',ksdd);write_csv('screw_per_type_recall.csv',types(exploratory+published))
    record=dict(created_at=datetime.now(timezone.utc).isoformat(),execution_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        command=subprocess.list2cmdline(sys.argv),exploratory_rows=480,published_rows=480,ksdd2_rows=1004,controls=controls,
        exploratory_source='artifacts/2026-12-27-push/confirm-train-448.npy and confirm-test-448.npy; fixed PREREG_RECONSTRUCTION.md',
        published_source='artifacts/sprint-2026-11-01/breadth/screw/predictions/screw__dinov2_vits14__k8__seed{0,1,2}.csv',
        ksdd2_source='exp/2026-12-27-ksdd2:experiments/2026-12-27-ksdd2/scores/kfull_seed1.npz',
        caveat='Old exploratory per-image arrays were not saved. These are explicitly new reconstructions of the already fixed old recipe, not original saved values or fresh confirmation. No dev-selected winner evaluated.')
    (OUT/'provenance.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf8')
    (OUT/'README.md').write_text('Per-image and per-type display records. See provenance.json and PREREG_RECONSTRUCTION.md. '
        'S2 published224,k8 and KSDD2 full seed1 are copied from saved predictions. '
        'Exploratory448,k16,seeds0/1/2 was reconstructed from existing feature caches under the fixed old recipe, with six controls. '
        'Per-type intervals are two-sided95% Clopper-Pearson per seed; images repeated across seeds are not independent. '
        'Public test data was already inspected. No independent factory or unseen-test validation is established.\n',encoding='utf8')

if __name__=='__main__':main()
