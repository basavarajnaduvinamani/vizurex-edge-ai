"""Restartable frozen KolektorSDD2 benchmark; no train-defect images are loaded."""
import argparse
import csv
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import subprocess
import sys
import time

import numpy as np
from PIL import Image
from scipy.stats import beta
from sklearn.metrics import roc_auc_score
import torch
from torchvision.transforms import functional as TF

ROOT = Path(__file__).resolve().parents[2]
EXP = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src'))
from visurex_fewshot.backbones import DinoV2Backbone
from visurex_fewshot.detector import DetectorConfig, KShotPatchNN
from patchcore.sampler import ApproximateGreedyCoresetSampler

def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(value, indent=2) + '\n')
    for attempt in range(10):
        try:
            temp.replace(path)
            break
        except PermissionError:
            if attempt == 9:
                raise
            time.sleep(.1 * (attempt+1))

def sha():
    return subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()

def setup():
    path = EXP / 'split.json'
    if path.exists():
        return json.loads(path.read_text())
    rows = list(csv.DictReader((EXP / 'dataset_files.csv').open()))
    normal = [r for r in rows if r['file'].startswith('train/') and r['defective'] == '0']
    test = [r for r in rows if r['file'].startswith('test/')]
    assert len(normal) == 2085 and len(test) == 1004
    held = set(np.random.default_rng(0).choice(len(normal), 417, replace=False).tolist())
    split = dict(seed=0, pool=[r for i, r in enumerate(normal) if i not in held],
                 calibration=[r for i, r in enumerate(normal) if i in held], test=test)
    save(path, split)
    return split

def tensor(path):
    with Image.open(path) as source:
        image = source.convert('RGB')
    scale = 448 / max(image.size)
    width, height = [max(1, round(v * scale)) for v in image.size]
    image = image.resize((width, height), Image.Resampling.BILINEAR)
    canvas = Image.new('RGB', (448, 448), (0, 0, 0))
    canvas.paste(image, ((448-width)//2, (448-height)//2))
    return TF.normalize(TF.to_tensor(canvas), (.485, .456, .406), (.229, .224, .225)).unsqueeze(0)

def extract(args):
    split = setup()
    rows = split['pool'] + split['calibration'] + split['test']
    meta = args.cache / 'features.json'
    path = args.cache / 'features.npy'
    args.cache.mkdir(parents=True, exist_ok=True)
    if meta.exists() and json.loads(meta.read_text()).get('completed') == len(rows):
        print('FEATURE CACHE COMPLETE', flush=True)
        return
    torch.set_num_threads(4)
    torch.manual_seed(0)
    model = DinoV2Backbone(image_size=448, device=torch.device('cuda'))
    # Normal-only smoke check before the official test feature extraction.
    if not (EXP / 'smoke.json').exists():
        shapes = []
        for row in split['pool'][:10]:
            tokens, grid = model.embed(tensor(args.data / row['file']))
            assert tokens.shape == (1, 1024, 384) and np.isfinite(tokens).all()
            shapes.append(list(tokens.shape))
        save(EXP / 'smoke.json', dict(n=10, shapes=shapes, grid=grid, passed=True, commit=sha()))
    start = 0
    times = []
    if meta.exists():
        previous = json.loads(meta.read_text())
        start = previous['completed']
        times = previous['feature_ms'][:start]
    array = np.lib.format.open_memmap(path, mode='r+' if path.exists() else 'w+',
                dtype='float32', shape=(len(rows), 1024, 384))
    torch.cuda.reset_peak_memory_stats()
    for i in range(start, len(rows)):
        inp = tensor(args.data / rows[i]['file'])
        torch.cuda.synchronize()
        t = time.perf_counter()
        tokens, _ = model.embed(inp)
        torch.cuda.synchronize()
        times.append(1000 * (time.perf_counter()-t))
        array[i] = tokens[0]
        if (i+1) % 10 == 0 or i+1 == len(rows):
            array.flush()
            save(meta, dict(completed=i+1, total=len(rows), feature_ms=times,
                 peak_cuda_bytes=torch.cuda.max_memory_allocated(), commit=sha(),
                 timing='Input tensor ready on CPU through GPU forward and feature copy to CPU; excludes image decode/resize'))
            print('EXTRACT', i+1, len(rows), flush=True)

class CachedNormSampler(ApproximateGreedyCoresetSampler):
    """Same inherited distance expression; cache the immutable bank's norm."""
    def _compute_batchwise_differences(self, a, b):
        key = (a.data_ptr(), tuple(a.shape), a.device)
        if getattr(self, '_key', None) != key:
            self._key = key
            self._norm = a.unsqueeze(1).bmm(a.unsqueeze(2)).reshape(-1, 1)
        bn = b.unsqueeze(1).bmm(b.unsqueeze(2)).reshape(1, -1)
        return (-2 * a.mm(b.T) + self._norm + bn).clamp(0, None).sqrt()

def sampler_smoke():
    source = np.random.default_rng(42).normal(size=(400, 384)).astype('float32')
    results = []
    for cls in (ApproximateGreedyCoresetSampler, CachedNormSampler):
        np.random.seed(7)
        torch.manual_seed(7)
        with torch.inference_mode():
            results.append(cls(.1, torch.device('cuda')).run(source))
    assert np.array_equal(*results), 'Cached norm sampler changed selected features'
    save(EXP / 'sampler_smoke.json', dict(n=400, retained=40, identical=True, seed=7, commit=sha()))

def bootstrap(y, scores):
    rng = np.random.default_rng(20261227)
    good = np.flatnonzero(y == 0)
    bad = np.flatnonzero(y == 1)
    values = []
    for _ in range(1000):
        ix = np.r_[rng.choice(good, len(good), replace=True), rng.choice(bad, len(bad), replace=True)]
        values.append(roc_auc_score(y[ix], scores[ix]))
    return np.quantile(values, [.025, .975]).tolist()

def condition(args):
    output = EXP / 'rows' / f'k{args.k}_seed{args.seed}.json'
    if output.exists():
        print('ALREADY COMPLETE', output, flush=True)
        return
    started = time.perf_counter()
    commit = sha()
    torch.set_num_threads(4)
    split = setup()
    features = np.load(args.cache / 'features.npy', mmap_mode='r')
    metadata = json.loads((args.cache / 'features.json').read_text())
    assert metadata['completed'] == len(features) == 3089
    pool = features[:1668]
    cal = features[1668:2085]
    test = features[2085:]
    chosen = np.arange(1668) if args.k == 'full' else np.sort(np.random.default_rng(args.seed).choice(1668, int(args.k), replace=False))
    save(EXP / 'references' / f'k{args.k}_seed{args.seed}.json',
         dict(seed=args.seed, k=args.k, files=[split['pool'][i]['file'] for i in chosen]))
    device = torch.device('cuda')
    torch.cuda.reset_peak_memory_stats()
    reference = np.asarray(pool[chosen])
    bank_path = args.cache / f'bank_k{args.k}_seed{args.seed}.npy'
    if args.k == 'full':
        if not (EXP / 'sampler_smoke.json').exists():
            sampler_smoke()
        if bank_path.exists():
            bank = np.load(bank_path)
        else:
            bank = reference.reshape(-1, 384)
            bank = bank / np.maximum(np.linalg.norm(bank, axis=-1, keepdims=True), 1e-12)
            np.random.seed(args.seed)
            torch.manual_seed(args.seed)
            with torch.inference_mode():
                bank = CachedNormSampler(.1, device).run(bank)
            np.save(bank_path, bank)
        detector = KShotPatchNN(DetectorConfig(metric='cosine', aggregation='mean_top'), args.seed, device=device)
        detector.grid = (32, 32)
        detector.memory_size = len(bank)
        detector._device_bank = torch.as_tensor(bank, device=device)
    else:
        detector = KShotPatchNN(DetectorConfig(metric='cosine', aggregation='mean_top'), args.seed, device=device)
        detector.fit(reference, (32, 32))
    del reference
    # Scores are checkpointed every ten images, so interrupted conditions resume.
    progress = args.cache / f'scores_k{args.k}_seed{args.seed}.json'
    scores = json.loads(progress.read_text()) if progress.exists() else []
    for group, offset in ((cal, 0), (test, len(cal))):
        for i in range(max(0, len(scores)-offset), len(group)):
            score = float(detector.predict(group[i:i+1])[0][0])
            scores.append(score)
            if len(scores) % 10 == 0 or i+1 == len(group):
                save(progress, scores)
                print('SCORE', args.k, args.seed, len(scores), 1421, flush=True)
    scores = np.asarray(scores)
    rank = math.ceil((len(cal)+1)*.97)
    tau = float(np.sort(scores[:len(cal)])[rank-1])
    predictions = scores[len(cal):] > tau
    y = np.array([int(r['defective']) for r in split['test']])
    caught, false = int(predictions[y == 1].sum()), int(predictions[y == 0].sum())
    good, bad = int((y == 0).sum()), int((y == 1).sum())
    selected = np.r_[np.flatnonzero(y == 0)[:10], np.flatnonzero(y == 1)[:10]]
    # Warm exact detector search; feature times are the saved actual GPU forward costs.
    detector.predict(test[selected[0]:selected[0]+1])
    search_ms = []
    for i in selected:
        torch.cuda.synchronize()
        t = time.perf_counter()
        detector.predict(test[i:i+1])
        torch.cuda.synchronize()
        search_ms.append((time.perf_counter()-t)*1000)
    feature_ms = [metadata['feature_ms'][2085+int(i)] for i in selected]
    combined = [a+b for a, b in zip(feature_ms, search_ms)]
    result = dict(k=args.k, seed=args.seed, image_auroc=float(roc_auc_score(y, scores[len(cal):])),
        auroc_ci=bootstrap(y, scores[len(cal):]), caught=caught, defects=bad, false_alarms=false, good=good,
        recall=caught/bad, recall_lower95=float(beta.ppf(.05, caught, bad-caught+1)) if caught else 0.,
        false_alarm_rate=false/good, far_upper95=float(beta.ppf(.95, false+1, good-false)) if false<good else 1.,
        threshold=tau, calibration_n=len(cal), rank=rank, bank_patches=detector.memory_size,
        timing_n=20, component_sum_median_ms=float(np.median(combined)),
        search_median_ms=float(np.median(search_ms)), feature_median_ms=float(np.median(feature_ms)),
        search_ms=search_ms, feature_ms=feature_ms, peak_cuda_bytes=torch.cuda.max_memory_allocated(),
        device=torch.cuda.get_device_name(0), command=' '.join(sys.argv), execution_commit=commit,
        elapsed_seconds=time.perf_counter()-started, completed_at=datetime.now(timezone.utc).isoformat(),
        timing_note='Sum of measured cached feature extraction cost and 20 warm search costs, not a fresh end-to-end capture measurement',
        label="real production images (KolektorSDD2), non-commercial licence; not our partner's parts")
    (EXP / 'scores').mkdir(exist_ok=True)
    np.savez_compressed(EXP / 'scores' / f'k{args.k}_seed{args.seed}.npz', scores=scores, labels=y)
    save(output, result)
    summarize()
    print(json.dumps(result, indent=2), flush=True)

def summarize():
    rows = [json.loads(p.read_text()) for p in sorted((EXP / 'rows').glob('*.json'))]
    if not rows:
        return
    for row in rows:
        row['auroc_ci_lower95'], row['auroc_ci_upper95'] = row['auroc_ci']
    fields = [k for k, v in rows[0].items() if not isinstance(v, (list, dict))]
    with (EXP / 'results.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)
    lines = ['# KolektorSDD2 results', '', "Real production images (KolektorSDD2), non-commercial licence; not our partner's parts.", '',
        'Fixed protocol and split are in PROTOCOL.md and split.json. Train: 2,331 images (2,085 normal, 246 defective excluded). Test: 1,004 (894 normal, 110 defective). Calibration: 417; reference pool: 1,668. Two exact archive copies excluded by canonical numeric filenames.', '',
        '|k|seed|AUROC [95% bootstrap CI]|caught/110|false alarms/894|component median ms (n=20)|', '|---|---|---|---|---|---|']
    for r in rows:
        lines.append(f"|{r['k']}|{r['seed']}|{r['image_auroc']} {r['auroc_ci']}|{r['caught']}/110|{r['false_alarms']}/894|{r['component_sum_median_ms']}|")
    lines += ['', 'Incomplete conditions have no reported result. GPU timing is the sum of separately measured encoder and warm-search components; decode/resize excluded. Bounds and exact commands/commits are in per-condition JSON. No partner deployment is implied.']
    (EXP / 'KSDD2_RESULTS.md').write_text('\n'.join(lines)+'\n')

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['setup', 'extract', 'condition', 'summarize'])
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--cache', type=Path, required=True)
    parser.add_argument('--k', choices=['8', '16', '64', 'full'], default='16')
    parser.add_argument('--seed', type=int, default=0)
    args = parser.parse_args()
    if args.mode == 'setup': setup()
    elif args.mode == 'extract': extract(args)
    elif args.mode == 'condition': condition(args)
    else: summarize()
