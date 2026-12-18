"""Paired image-score aggregation check. Never overwrites prior run records."""
from __future__ import annotations
import argparse, csv, hashlib, importlib.metadata, json, math, os, platform, statistics, subprocess, sys, threading, time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PRIVATE = ROOT / 'artifacts/2026-12-18-aggregation'
os.environ['HF_HOME'] = str(ROOT / 'artifacts/finish-fewshot/cache/huggingface')
os.environ['TORCH_HOME'] = str(ROOT / 'artifacts/finish-fewshot/cache/torch')
os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
sys.path.insert(0, str(ROOT / 'src'))
import numpy as np
import torch
from visurex_fewshot import backbones, data, detector, metrics

METHODS = ['patchcore_wrn50', 'dinov2_vits14']
METRICS = ['image_auroc', 'defect_recall', 'false_alarm_rate']
PROGRESS = [time.monotonic()]

def heartbeat():
    PROGRESS[0] = time.monotonic()

def stall_watchdog():
    while True:
        time.sleep(30)
        if time.monotonic() - PROGRESS[0] > 900:
            print('STALL: no completed image/seed in 900 seconds; checkpoints retained.', flush=True)
            os._exit(124)

def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''): h.update(chunk)
    return h.hexdigest()

def write_new(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as f: json.dump(obj, f, indent=2)

def source(category):
    p = ROOT / 'artifacts/sprint-2026-11-01/breadth' / category / 'results.json'
    return p, json.loads(p.read_text())

def originals(category, method):
    p, payload = source(category)
    return p, payload, {int(r['seed']): r for r in payload['runs'] if r['method'] == method and str(r['k']) == '8'}

def snapshot(categories):
    files = [ROOT / 'docs/sprint/S2_RESULTS/per_seed.csv', ROOT / 'docs/sprint/S2_RESULTS/summary.json']
    files += list((ROOT / 'src/visurex_fewshot').glob('*.py'))
    files += [ROOT / 'src/patchcore/datasets/mvtec.py', ROOT / 'src/patchcore/common.py']
    intake = json.loads((ROOT / 'docs/results/FEWSHOT_2026-10-30/model-intake.json').read_text())
    for weight in intake['weights']:
        p = ROOT / weight['path']; assert sha(p) == weight['sha256'], str(p)
        files.append(p)
    for category in categories:
        p, payload = source(category); files.append(p)
        for r in payload['runs']:
            if str(r['k']) == '8':
                for name in ['predictions_path', 'calibration_path']:
                    f = p.parent / r[name]; assert sha(f) == r[name.replace('_path','_sha256')]
                    files.append(f)
    return {str(p.relative_to(ROOT)): sha(p) for p in files}

def embed_selected(backbone, dataset, indices, cache, label):
    """Cache only the needed references, calibration and tests; batch size stays one."""
    target = cache / (label + '.npy')
    names = [Path(dataset.data_to_iterate[i][2]).name for i in indices]
    if target.exists():
        metadata = json.loads(target.with_suffix('.json').read_text())
        assert metadata['indices'] == indices and metadata['names'] == names
        return np.load(target, mmap_mode='r'), tuple(metadata['grid'])
    cache.mkdir(parents=True, exist_ok=True)
    # Incomplete feature files never count as a completed cache.
    partial = cache / (label + '.partial.npy')
    if partial.exists(): raise RuntimeError(f'Incomplete cache requires a fresh cache path: {partial}')
    array = None; began = time.perf_counter()
    for j, i in enumerate(indices):
        image = dataset[i]['image'].unsqueeze(0)
        features, grid = backbone.embed(image)
        if array is None: array = np.lib.format.open_memmap(partial, mode='w+', dtype=np.float32, shape=(len(indices), *features.shape[1:]))
        array[j] = features[0]
        heartbeat()
        if (j + 1) % 20 == 0: print(f'EMBED {label} {j+1}/{len(indices)}', flush=True)
    array.flush(); del array
    partial.rename(target)
    write_new(target.with_suffix('.json'), dict(indices=indices, names=names, grid=list(grid), seconds=time.perf_counter()-began))
    return np.load(target, mmap_mode='r'), tuple(grid)

def run_pair(category, method, smoke):
    mode = 'smoke' if smoke else 'full'
    seeds = [0] if smoke else [0, 1, 2]
    out = PRIVATE / mode / category / method
    completed = [out / f'seed{seed}.json' for seed in seeds]
    if all(p.exists() for p in completed): return
    p, payload, saved = originals(category, method)
    assert sorted(saved) == [0,1,2]
    assert payload['resize'] == 256 and payload['imagesize'] == 224
    splits = data.load_splits(str(ROOT / 'data/raw/mvtec_ad'), category, 256, 224)
    pool = [Path(x[2]).name for x in splits['train'].data_to_iterate]
    indices = {seed: data.select_shots(len(pool), '8', seed).tolist() for seed in seeds}
    for seed in seeds:
        assert [pool[i] for i in indices[seed]] == saved[seed]['references']
        assert saved[seed]['detector']['coreset_fraction'] is None
        assert saved[seed]['detector']['masking'] is False
        cal = json.loads((p.parent / saved[seed]['calibration_path']).read_text())
        assert [Path(x[2]).name for x in splits['val'].data_to_iterate] == cal['validation_images']
    union = sorted(set(i for selected in indices.values() for i in selected))
    torch.manual_seed(0)
    model = (backbones.PatchCoreBackbone('wideresnet50', ('layer2','layer3'), 224, 1024, 384, 3, pretrained=True, device=torch.device('cpu'))
             if method == 'patchcore_wrn50' else backbones.DinoV2Backbone('vit_small_patch14_dinov2.lvd142m', 224, True, torch.device('cpu')))
    cache = PRIVATE / 'cache' / mode / category / method
    train, grid = embed_selected(model, splits['train'], union, cache, 'reference_union')
    val, val_grid = embed_selected(model, splits['val'], list(range(len(splits['val']))), cache, 'validation')
    test_indices = list(range(min(10, len(splits['test']))) if smoke else range(len(splits['test'])))
    test, test_grid = embed_selected(model, splits['test'], test_indices, cache, 'test')
    assert grid == val_grid == test_grid
    del model
    lookup = {i:j for j,i in enumerate(union)}
    for seed, target in zip(seeds, completed):
        if target.exists(): continue
        start = time.perf_counter()
        old_config = detector.DetectorConfig(**saved[seed]['detector'])
        new_rule = 'mean_top' if method == 'patchcore_wrn50' else 'max'
        new_config = detector.DetectorConfig(metric=old_config.metric, aggregation=new_rule, top_fraction=0.01)
        nn = detector.KShotPatchNN(old_config, seed=seed, num_workers=4)
        nn.fit(np.asarray(train[[lookup[i] for i in indices[seed]]]), grid)
        alternate = detector.KShotPatchNN(new_config, seed=seed, num_workers=4)
        vp = nn.patch_scores(val)
        vc = nn.image_scores(vp); vn = alternate.image_scores(vp)
        old_threshold = metrics.validation_threshold(vc); new_threshold = metrics.validation_threshold(vn)
        cal = json.loads((p.parent / saved[seed]['calibration_path']).read_text())
        assert np.allclose(vc, cal['validation_scores'], atol=5e-6, rtol=0), 'Original calibration failed reproduction'
        with (p.parent / saved[seed]['predictions_path']).open(newline='') as f: old_predictions = list(csv.DictReader(f))
        current_scores=[]; new_scores=[]; labels=[]; names=[]
        for i in test_indices:
            heartbeat()
            patch = nn.patch_scores(test[i:i+1])
            current_scores.append(float(nn.image_scores(patch)[0])); new_scores.append(float(alternate.image_scores(patch)[0]))
            path = Path(splits['test'].data_to_iterate[i][2]); name = path.relative_to(ROOT / 'data/raw/mvtec_ad' / category / 'test').as_posix()
            label = int(splits['test'].data_to_iterate[i][1] != 'good')
            assert name == old_predictions[i]['image'] and label == int(old_predictions[i]['label'])
            names.append(name); labels.append(label)
        saved_scores = [float(old_predictions[i]['score']) for i in test_indices]
        assert np.allclose(current_scores, saved_scores, atol=5e-6, rtol=0), 'Original test scores failed reproduction'
        assert np.array_equal(np.asarray(current_scores)>=old_threshold, [int(old_predictions[i]['predicted']) for i in test_indices]), 'Original decisions changed'
        reproduced = metrics.image_metrics(current_scores, labels, old_threshold)
        result = metrics.image_metrics(new_scores, labels, new_threshold)
        if not smoke:
            for key in METRICS:
                assert abs(reproduced[key]-saved[seed][key]) < 1e-12, (category,method,seed,key)
        record = dict(category=category, method=method, k=8, seed=seed, mode=mode, grid=list(grid), patch_count=grid[0]*grid[1],
                      top_T=max(1,math.ceil(.01*grid[0]*grid[1])), references=saved[seed]['references'],
                      source=str(p.relative_to(ROOT)), original_config=old_config.to_dict(), new_config=new_config.to_dict(),
                      calibration_images=cal['validation_images'], original_reproduced=reproduced, changed=result,
                      original_test_max_abs_delta=float(np.max(np.abs(np.asarray(current_scores)-saved_scores))),
                      original_calibration_max_abs_delta=float(np.max(np.abs(vc-cal['validation_scores']))),
                      original_decision_parity=True, seconds=time.perf_counter()-start)
        write_new(out / f'seed{seed}_predictions.json',dict(test_images=names,labels=labels,original_scores=current_scores,changed_scores=new_scores,
                    calibration_original=vc.tolist(),calibration_changed=vn.tolist(),threshold_original=old_threshold,threshold_changed=new_threshold))
        write_new(target,record)
        print('COMPLETE',category,method,seed,json.dumps(result),flush=True)

def summarize(categories):
    records=[]; raw=[]
    for cat in categories:
        for method in METHODS:
            p,payload,old=originals(cat,method)
            for seed in [0,1,2]:
                f=PRIVATE/'full'/cat/method/f'seed{seed}.json';new=json.loads(f.read_text())
                for variant,rule,m in [('existing',old[seed]['detector']['aggregation'],old[seed]),('changed',new['new_config']['aggregation'],new['changed'])]:
                    raw.append(dict(category=cat,method=method,aggregation=rule,variant=variant,k=8,seed=seed,**{key:m[key] for key in METRICS},
                                    threshold=m['threshold'],tp=m['tp'],fp=m['fp'],tn=m['tn'],fn=m['fn'],source=str(p.relative_to(ROOT)) if variant=='existing' else str(f.relative_to(ROOT))))
            for variant in ['existing','changed']:
                selected=[r for r in raw if r['category']==cat and r['method']==method and r['variant']==variant]
                records.append(dict(category=cat,method=method,aggregation=selected[0]['aggregation'],variant=variant,k=8,n_seeds=3,
                    **{key:statistics.mean(r[key] for r in selected) for key in METRICS},
                    **{key+'_seed_sd':statistics.pstdev(r[key] for r in selected) for key in METRICS}))
    for method in METHODS:
        for variant in ['existing','changed']:
            chosen=[r for r in records if r['method']==method and r['variant']==variant]
            assert len(chosen)==15
            records.append(dict(category='MACRO',method=method,aggregation=chosen[0]['aggregation'],variant=variant,k=8,n_seeds=3,
                **{key:statistics.mean(r[key] for r in chosen) for key in METRICS},
                **{key+'_seed_sd':statistics.pstdev(statistics.mean(r[key] for r in raw if r['method']==method and r['variant']==variant and r['seed']==seed) for seed in [0,1,2]) for key in METRICS}))
    for filename, rows in [('results.csv',records),('per_seed.csv',raw)]:
        with (HERE/filename).open('x',newline='',encoding='utf-8') as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    macro=[]
    for method in METHODS:
        for variant in ['existing','changed']:
            values=[r['image_auroc'] for r in records if r['category']!='MACRO' and r['method']==method and r['variant']==variant]
            rng=np.random.default_rng(20261218); samples=np.asarray(values)[rng.integers(0,15,size=(10000,15))].mean(axis=1)
            macro.append(dict(method=method,variant=variant,category_bootstrap_ci95=np.percentile(samples,[2.5,97.5]).tolist(),n_categories=15,bootstrap_replicates=10000,
                macro_auroc_by_seed=[statistics.mean(r['image_auroc'] for r in raw if r['method']==method and r['variant']==variant and r['seed']==seed) for seed in [0,1,2]]))
    write_new(HERE/'macro.json',macro)
    parity=[]
    for cat in categories:
        for method in METHODS:
            for seed in [0,1,2]:
                p=PRIVATE/'full'/cat/method/f'seed{seed}.json'
                parity.append(json.loads(p.read_text()))
    write_new(HERE/'parity_checks.json',parity)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--phase',choices=['smoke','full'],required=True)
    args=parser.parse_args();torch.set_num_threads(4);torch.manual_seed(0)
    categories=data.find_categories(str(ROOT/'data/raw/mvtec_ad'));assert len(categories)==15
    before=snapshot(categories)
    provenance=PRIVATE/(args.phase+'_provenance.json')
    if provenance.exists(): assert json.loads(provenance.read_text())['source_hashes']==before
    else:
        write_new(provenance,dict(start_utc=datetime.now(timezone.utc).isoformat(),argv=sys.argv,source_hashes=before,
             python=sys.version,processor=platform.processor(),device='cpu',torch_threads=4,
             available_gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
             packages={p:importlib.metadata.version(p) for p in ['torch','torchvision','timm','numpy','faiss-cpu','scikit-learn']}))
    start=time.perf_counter()
    threading.Thread(target=stall_watchdog,daemon=True).start()
    for category in (['bottle'] if args.phase=='smoke' else categories):
        if args.phase=='full':
            audit=subprocess.run([sys.executable,str(ROOT/'scripts/validate_mvtec_category.py'),str(ROOT/'data/raw/mvtec_ad'),'--category',category],capture_output=True,text=True)
            assert audit.returncode==0,audit.stdout+audit.stderr
            f=PRIVATE/'audits'/(category+'.json')
            if not f.exists():write_new(f,dict(returncode=audit.returncode,stdout=audit.stdout))
        for method in METHODS:run_pair(category,method,args.phase=='smoke')
    assert snapshot(categories)==before,'Existing source/results changed'
    completed=PRIVATE/(args.phase+'_completed.json')
    if not completed.exists():
        write_new(completed,dict(end_utc=datetime.now(timezone.utc).isoformat(),invocation_seconds=time.perf_counter()-start,source_hashes_unchanged=True))
    if args.phase=='full':
        summarize(categories)
        write_new(HERE/'run_metadata.json',dict(provenance=json.loads(provenance.read_text()),completion=json.loads((PRIVATE/'full_completed.json').read_text()),
            protocol_changes=['Image aggregation changed; thresholds recalibrated using identical policy/images',
             'Only the union of selected reference features extracted; unused pool features omitted',
             'Shared patch distances reused for both aggregations; maps omitted because image metrics do not use them'],
            study_status='Post-hoc exploratory fairness ablation on previously inspected MVTec AD, not a new preregistration'))

if __name__=='__main__':main()
