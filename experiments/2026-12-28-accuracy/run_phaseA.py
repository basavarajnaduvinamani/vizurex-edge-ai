"""T-ACC Phase A: AnomalyDINO-style few-shot / full-shot anomaly detection on VisA (MVTec AD / MVTec AD 2 loaders for Phase B).

Faithful re-implementation of AnomalyDINO (WACV 2025), github.com/dammsi/AnomalyDINO
commit dd35b0f1f6ff6146d196fe4efd3457a58ebcb1e0 (see README.md for the setting-by-setting match and the deviations).

Tuning rule: VisA only. Every VisA test image is assigned once to the tune half (T) or the report half (H) by
splits/visa_split.json (deterministic, committed). Thresholds come from held-out TRAIN normals only.
Resume-safe: a finished (config, category, seed, subset) row in the CSV is skipped.
"""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.stats import beta
from sklearn.decomposition import PCA
from sklearn.metrics import roc_auc_score

EXP = Path(__file__).resolve().parent
ROOT = EXP.parents[1]
ANOMALYDINO_COMMIT = 'dd35b0f1f6ff6146d196fe4efd3457a58ebcb1e0'
SPLIT_SEED = 20261228
VISA_CATEGORIES = ['candle', 'capsules', 'cashew', 'chewinggum', 'fryum', 'macaroni1', 'macaroni2',
                   'pcb1', 'pcb2', 'pcb3', 'pcb4', 'pipe_fryum']
MVTEC_CATEGORIES = ['bottle', 'cable', 'capsule', 'carpet', 'grid', 'hazelnut', 'leather', 'metal_nut', 'pill',
                    'screw', 'tile', 'toothbrush', 'transistor', 'wood', 'zipper']
# AnomalyDINO src/utils.py get_dataset_info: masking_default for MVTec (agnostic); VisA: all True; custom (AD2): False
MVTEC_MASK = {'capsule', 'hazelnut', 'pill', 'screw', 'toothbrush'}
IMAGE_EXT = {'.png', '.jpg', '.jpeg', '.bmp', '.tif', '.tiff'}


# ----------------------------------------------------------------------------------------------- core (tested)
def mean_top1p(distances):
    """AnomalyDINO post_eval.mean_top1p: mean of the top 1% patch distances (max if fewer than 100 patches).
    Computed over the FULL patch grid, masked-out patches count as 0 (as in detection.py)."""
    d = np.asarray(distances, dtype=np.float64).ravel()
    n = int(len(d) * 0.01)
    if n == 0:
        return float(d.max())
    return float(np.mean(np.sort(d)[::-1][:n]))


def background_mask(last_features, grid, threshold=10.0, kernel_size=3, border=0.2):
    """AnomalyDINO DINOv2Wrapper.compute_background_mask (zero-shot PCA masking), bit-for-bit incl. its quirk:
    dilate/close act on the flattened (N, 1) mask, i.e. along patch rows only."""
    pca = PCA(n_components=1, svd_solver='randomized', random_state=0)  # seeded per image (PROTOCOL.md)
    first_pc = pca.fit_transform(np.asarray(last_features, dtype=np.float32))
    mask = first_pc > threshold
    m = mask.reshape(grid)[int(grid[0] * border):int(grid[0] * (1 - border)),
                           int(grid[1] * border):int(grid[1] * (1 - border))]
    if m.sum() <= m.size * 0.35:
        mask = -first_pc > threshold
    kernel = np.ones((kernel_size, kernel_size), np.uint8)
    mask = cv2.dilate(mask.astype(np.uint8), kernel).astype(bool)
    mask = cv2.morphologyEx(mask.astype(np.uint8), cv2.MORPH_CLOSE, kernel).astype(bool)
    return mask.reshape(-1)


def rotate_image(image, angle):
    """AnomalyDINO utils.rotate_image (cv2, same size, reflect-101 border)."""
    center = tuple(np.array(image.shape[1::-1]) / 2)
    mat = cv2.getRotationMatrix2D(center, angle, 1.0)
    return cv2.warpAffine(image, mat, image.shape[1::-1], flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_DEFAULT)


def rotation_angles(step):
    """step 0 -> no augmentation; 45 -> AnomalyDINO default (0, 45, ..., 315); 30 -> 12 angles."""
    return (0,) if not step else tuple(range(0, 360, step))


def dists2map(dists, shape):
    """AnomalyDINO utils.dists2map: bilinear upsampling to image size, then Gaussian sigma=4."""
    d = cv2.resize(np.asarray(dists, np.float32), (shape[1], shape[0]), interpolation=cv2.INTER_LINEAR)
    return gaussian_filter(d, sigma=4)


def threshold_from_normals(scores, pct=96.0):
    """A4: threshold = pct-th percentile (numpy linear) of scores on held-out TRAIN normals."""
    return float(np.percentile(np.asarray(scores, np.float64), pct))


def clopper_pearson(x, n, alpha=0.05):
    """Two-sided exact (1-alpha) interval for x successes in n trials."""
    if n == 0:
        return float('nan'), float('nan')
    lo = 0.0 if x == 0 else float(beta.ppf(alpha / 2, x, n - x + 1))
    hi = 1.0 if x == n else float(beta.ppf(1 - alpha / 2, x + 1, n - x))
    return lo, hi


def oracle_recall_at_fa(scores, labels, max_fa=0.05):
    """ORACLE (test-set-chosen threshold): best recall with false-alarm rate <= max_fa; flag = score > t."""
    s, y = np.asarray(scores, np.float64), np.asarray(labels).astype(bool)
    good, bad = np.sort(s[~y]), s[y]
    allowed = int(math.floor(max_fa * len(good) + 1e-9))  # normals allowed above t
    t = good[len(good) - allowed - 1] if allowed < len(good) else -np.inf
    return float((bad > t).mean()), float((good > t).mean())


def greedy_coreset(features, ratio, proj_dim=128, seed=0, device='cpu', max_size=None):
    """PatchCore approximate greedy coreset (random projection to proj_dim, start at a random point)."""
    import torch
    n = features.shape[0]
    m = max(1, int(n * ratio)) if max_size is None else min(max(1, int(n * ratio)), max_size)
    if m >= n:
        return np.arange(n)
    g = torch.Generator().manual_seed(seed)
    proj = torch.randn(features.shape[1], proj_dim, generator=g) / math.sqrt(proj_dim)
    dtype = torch.float16 if str(device).startswith('cuda') else torch.float32
    z = torch.cat([torch.from_numpy(features[i:i + 65536]).float() @ proj for i in range(0, n, 65536)]).to(device, dtype)
    first = int(torch.randint(n, (1,), generator=g))
    mind = torch.full((n,), float('inf'), device=device)
    chosen = [first]
    last = z[first:first + 1]
    # Optional exact-state checkpoint; no sampler rule or requested ratio changes.
    checkpoint = None
    if os.environ.get('VISUREX_CORESET_CHECKPOINT'):
        digest=hashlib.sha256()
        for i in range(0,n,65536):digest.update(np.ascontiguousarray(features[i:i+65536]).view(np.uint8))
        identity=hashlib.sha256(json.dumps([digest.hexdigest(),ratio,proj_dim,seed,str(device),m]).encode()).hexdigest()
        checkpoint=Path(os.environ['VISUREX_CORESET_CHECKPOINT'])/(identity+'.npz')
        checkpoint.parent.mkdir(parents=True,exist_ok=True)
        if checkpoint.exists():
            with np.load(checkpoint) as previous:
                chosen=previous['chosen'].tolist()
                mind=torch.from_numpy(previous['mind']).to(device)
            last=z[chosen[-1]:chosen[-1]+1]
    def persist():
        if checkpoint is not None:
            tmp=checkpoint.with_suffix('.tmp')
            with tmp.open('wb') as f:np.savez(f,chosen=np.array(chosen),mind=mind.cpu().numpy())
            tmp.replace(checkpoint)
    for iteration in range(len(chosen)-1,m-1):
        if iteration%100==0 and os.environ.get('VISUREX_PHASE_DEADLINE_EPOCH') and time.time()>float(os.environ['VISUREX_PHASE_DEADLINE_EPOCH']):
            persist();raise TimeoutError('Strict phase deadline reached; incomplete coreset is never used')
        d = ((z - last) ** 2).sum(1, dtype=torch.float32)
        mind = torch.minimum(mind, d)
        nxt = int(torch.argmax(mind))
        chosen.append(nxt)
        last = z[nxt:nxt + 1]
        if len(chosen)==20 or len(chosen)%1000==0:
            persist();print('CORESET',len(chosen),m,flush=True)
    persist()
    return np.array(sorted(chosen))


def nn_cosine_distance(queries, bank, chunk=16384):
    """1-NN cosine distance (1 - max cos). Equals AnomalyDINO's faiss L2 on L2-normalised vectors / 2."""
    import torch
    q = torch.nn.functional.normalize(queries.float(), dim=-1).to(bank.dtype)
    best = torch.full((q.shape[0],), -2.0, device=q.device)
    for i in range(0, bank.shape[0], chunk):
        best = torch.maximum(best, (q @ bank[i:i + chunk].T).float().max(1).values)
    return (1.0 - best).clamp_min(0)


def make_visa_split(csv_path, seed=SPLIT_SEED):
    """Deterministic per-category, per-label 50/50 tune/report split of the official VisA 1cls test set."""
    rows = list(csv.DictReader(open(csv_path, encoding='utf8')))
    out = {'seed': seed, 'csv_sha256': hashlib.sha256(Path(csv_path).read_bytes()).hexdigest(),
           'rule': 'per category and label: sorted by path, permuted by default_rng([seed, category index, label]), '
                   'first floor(n/2) -> tune, rest -> report', 'categories': {}}
    for ci, cat in enumerate(VISA_CATEGORIES):
        entry = {'tune': [], 'report': []}
        for li, label in enumerate(('normal', 'anomaly')):
            items = sorted(r['image'] for r in rows if r['object'] == cat and r['split'] == 'test' and r['label'] == label)
            perm = np.random.default_rng([seed, ci, li]).permutation(len(items))
            half = len(items) // 2
            entry['tune'] += sorted(items[i] for i in perm[:half])
            entry['report'] += sorted(items[i] for i in perm[half:])
        out['categories'][cat] = entry
    return out


RESERVED_REFS = 48  # k <= 16 with seeds 0, 1, 2 uses the first 48 sorted train normals (PROTOCOL.md)


def reference_and_calibration(train_sorted, k, seed):
    """References exactly as AnomalyDINO (sorted train/good names, slice [seed*k:(seed+1)*k]).
    Calibration (PROTOCOL.md A1): floor(20%) of the normals after the first 48, chosen by default_rng(0), never
    references. Full-shot references = every train normal that is not a calibration normal."""
    rest = list(range(RESERVED_REFS, len(train_sorted)))
    pick = np.random.default_rng(0).choice(len(rest), int(math.floor(0.2 * len(rest))), replace=False)
    cal_idx = sorted(rest[i] for i in pick)
    cal = [train_sorted[i] for i in cal_idx]
    if k == 'full':
        cal_set = set(cal_idx)
        refs = [x for i, x in enumerate(train_sorted) if i not in cal_set]
    else:
        if (seed + 1) * k > RESERVED_REFS:
            raise ValueError(f'k={k} seed={seed} would use normals beyond the reserved first {RESERVED_REFS}')
        refs = train_sorted[seed * k:(seed + 1) * k]
    assert not set(map(id, refs)) & set(map(id, cal))
    return refs, cal


# ----------------------------------------------------------------------------------------------- data
class Item:
    __slots__ = ('path', 'label', 'mask', 'key')

    def __init__(self, path, label, mask=None, key=None):
        self.path, self.label, self.mask, self.key = str(path), int(label), (str(mask) if mask else None), key or str(path)


def _imgs(folder):
    folder = Path(folder)
    return sorted(p for p in folder.iterdir() if p.suffix.lower() in IMAGE_EXT) if folder.is_dir() else []


def load_visa(root, cat, split, subset):
    """Raw archive layout (root/<cat>/Data/Images/...) or the 1cls-converted layout (root/<cat>/{train,test}/...)."""
    root = Path(root)
    rows = [r for r in csv.DictReader(open(EXP / 'splits' / 'visa_1cls.csv', encoding='utf8')) if r['object'] == cat]
    raw = (root / cat / 'Data').is_dir()

    def path(r, kind='image'):
        if raw:
            return root / r[kind]
        name = Path(r['image']).name
        if kind == 'mask':
            return root / cat / 'ground_truth' / 'bad' / (Path(name).stem + '.png')
        return root / cat / r['split'] / ('good' if r['label'] == 'normal' else 'bad') / name
    train = sorted((r for r in rows if r['split'] == 'train'), key=lambda r: Path(r['image']).name)
    train = [Item(path(r), 0, key=r['image']) for r in train]
    keep = None if subset == 'all' else set(split['categories'][cat][subset])
    test = [Item(path(r), r['label'] == 'anomaly', path(r, 'mask') if r['mask'] else None, r['image'])
            for r in sorted((r for r in rows if r['split'] == 'test'), key=lambda r: r['image'])
            if keep is None or r['image'] in keep]
    return train, None, test


def load_mvtec(root, cat, subset):
    """MVTec AD layout. Phase B only (development data): subset must be 'all'."""
    base = Path(root) / cat
    train = [Item(p, 0) for p in _imgs(base / 'train' / 'good')]
    test = []
    for d in sorted(p for p in (base / 'test').iterdir() if p.is_dir()):
        for p in _imgs(d):
            m = base / 'ground_truth' / d.name / f'{p.stem}_mask.png'
            test.append(Item(p, d.name != 'good', m if m.exists() else None))
    return train, None, test


def load_mvtec_ad2(root, cat, subset):
    """MVTec AD 2 layout: train/good, validation/good (calibration), test_public/{good,bad,ground_truth/bad}."""
    base = Path(root) / cat
    train = [Item(p, 0) for p in _imgs(base / 'train' / 'good')]
    cal = [Item(p, 0) for p in _imgs(base / 'validation' / 'good')] or None
    test = [Item(p, 0) for p in _imgs(base / 'test_public' / 'good')]
    for p in _imgs(base / 'test_public' / 'bad'):
        m = base / 'test_public' / 'ground_truth' / 'bad' / f'{p.stem}_mask.png'
        test.append(Item(p, 1, m if m.exists() else None))
    return train, cal, test


def read_rgb(path):
    img = cv2.imread(str(path), cv2.IMREAD_COLOR)  # AnomalyDINO reads with cv2 then converts BGR->RGB
    if img is None:
        raise FileNotFoundError(path)
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)


def read_mask(path, shape):
    if path is None:
        return np.zeros(shape, bool)
    m = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    if m.shape != tuple(shape):
        m = cv2.resize(m, (shape[1], shape[0]), interpolation=cv2.INTER_NEAREST)
    return m > 0


# ----------------------------------------------------------------------------------------------- model
class Backbone:
    """DINOv2 ViT, AnomalyDINO preprocessing: resize SMALLER edge to `res` (bicubic, antialias), ImageNet norm,
    crop bottom/right to a multiple of 14. Returns (features (N,D), last-block features for masking, grid)."""

    def __init__(self, name, res, layers='last', weights='hub', fp16=False, device='cuda'):
        import torch
        from torchvision import transforms
        self.torch, self.device, self.fp16, self.res = torch, device, fp16, res
        if weights == 'hub':
            pinned = os.environ.get('VISUREX_DINOV2_SOURCE')
            self.model = (torch.hub.load(pinned, name, source='local') if pinned
                          else torch.hub.load('facebookresearch/dinov2', name))
        elif weights == 'timm':
            import timm
            self.model = timm.create_model({'dinov2_vits14': 'vit_small_patch14_dinov2.lvd142m',
                                            'dinov2_vitb14': 'vit_base_patch14_dinov2.lvd142m'}[name],
                                           pretrained=True, dynamic_img_size=True)
        elif weights == 'random':  # tests / offline smoke only, meaningless scores
            import timm
            self.model = timm.create_model({'dinov2_vits14': 'vit_small_patch14_dinov2',
                                            'dinov2_vitb14': 'vit_base_patch14_dinov2'}[name],
                                           pretrained=False, dynamic_img_size=True)
        else:
            raise ValueError(weights)
        self.kind = 'hub' if weights == 'hub' else 'timm'
        self.model.eval().to(device)
        if fp16:
            self.model.half()
        n = len(self.model.blocks)
        if layers == 'last':
            self.sel = [n - 1]
        elif layers == 'mid+last':
            self.sel = [n // 2 - 1, n - 1]  # ViT-S/B (12 blocks): blocks 5 and 11 (0-based)
        else:
            self.sel = sorted({int(x) % n for x in str(layers).split(',')})
        self.blocks = sorted(set(self.sel) | {n - 1})
        self.last = n - 1
        self.transform = transforms.Compose([
            transforms.ToPILImage(),
            transforms.Resize(res, interpolation=transforms.InterpolationMode.BICUBIC, antialias=True),
            transforms.ToTensor(),
            transforms.Normalize((0.485, 0.456, 0.406), (0.229, 0.224, 0.225))])

    def prepare(self, rgb):
        t = self.transform(rgb)
        h, w = t.shape[1] - t.shape[1] % 14, t.shape[2] - t.shape[2] % 14
        return t[:, :h, :w], (h // 14, w // 14)

    def __call__(self, rgb):
        torch = self.torch
        x, grid = self.prepare(rgb)
        x = x.unsqueeze(0).to(self.device)
        if self.fp16:
            x = x.half()
        with torch.inference_mode():
            if self.kind == 'hub':
                outs = self.model.get_intermediate_layers(x, n=self.blocks)  # final norm applied
            else:
                outs = self.model.forward_intermediates(x, indices=self.blocks, norm=True, output_fmt='NLC',
                                                        intermediates_only=True)
            outs = {b: o[0] for b, o in zip(self.blocks, outs)}
            last = outs[self.last].float()
            if len(self.sel) == 1:
                feats = outs[self.sel[0]].float()
            else:  # AnomalyDINO _combine_layers: mean of L2-normalised block features
                feats = torch.stack([torch.nn.functional.normalize(outs[b].float(), dim=-1) for b in self.sel]).mean(0)
        return feats, last, grid


# ----------------------------------------------------------------------------------------------- run
def config_id(a, cat_k):
    return (f"{a.dataset}_{a.backbone}_{a.res}_k{cat_k}_L{a.layers}_m{a.mask}_r{a.rot}"
            f"{'_cs' + str(a.coreset) if cat_k == 'full' else ''}{'_fp16' if a.fp16 else ''}_{a.weights}")


def use_mask(a, dataset, cat):
    if a.mask == 'off':
        return False
    if a.mask == 'on':
        return True
    return {'visa': True, 'mvtec': cat in MVTEC_MASK, 'mvtec_ad2': False}[dataset]


def score_items(model, items, bank, masking, want_maps, pixel_side, sync):
    scores, times, pix_s, pix_y = [], [], [], []
    for it in items:
        if os.environ.get('VISUREX_PHASE_DEADLINE_EPOCH') and time.time()>float(os.environ['VISUREX_PHASE_DEADLINE_EPOCH']):raise TimeoutError('Strict phase deadline; unfinished score row not published')
        t0 = time.perf_counter()
        rgb = read_rgb(it.path)
        feats, last, grid = model(rgb)
        keep = background_mask(last.cpu().numpy(), grid) if masking else np.ones(feats.shape[0], bool)
        d = np.zeros(feats.shape[0], np.float64)
        if keep.any():
            d[keep] = nn_cosine_distance(feats[model.torch.from_numpy(keep).to(feats.device)], bank).cpu().numpy()
        s = mean_top1p(d)
        sync()
        times.append((time.perf_counter() - t0) * 1000)
        scores.append(s)
        if want_maps:
            h0, w0 = rgb.shape[:2]
            amap = dists2map(d.reshape(grid), (h0, w0))  # as AnomalyDINO: grid map stretched to the full image
            gt = read_mask(it.mask, (h0, w0))
            if pixel_side:
                f = pixel_side / min(h0, w0)
                size = (max(1, round(w0 * f)), max(1, round(h0 * f)))
            else:
                size = (w0, h0)
            full = amap
            pix_s.append(cv2.resize(full, size, interpolation=cv2.INTER_LINEAR).ravel().astype(np.float16))
            pix_y.append(cv2.resize(gt.astype(np.uint8), size, interpolation=cv2.INTER_NEAREST).ravel().astype(bool))
    return np.array(scores), np.array(times), pix_s, pix_y


def build_bank(model, refs, angles, coreset, device, seed, fp16):
    torch = model.torch
    feats = []
    for it in refs:
        if os.environ.get('VISUREX_PHASE_DEADLINE_EPOCH') and time.time()>float(os.environ['VISUREX_PHASE_DEADLINE_EPOCH']):raise TimeoutError('Strict phase deadline during bank assembly')
        rgb = read_rgb(it.path)
        for ang in angles:  # references are NOT masked (AnomalyDINO default mask_ref_images=False)
            f, _, _ = model(rotate_image(rgb, ang) if ang else rgb)
            feats.append(torch.nn.functional.normalize(f, dim=-1).cpu().half() if fp16 else
                         torch.nn.functional.normalize(f, dim=-1).cpu())
    bank = torch.cat(feats)
    if coreset:
        idx = greedy_coreset(bank.float().numpy(), coreset, seed=seed, device=device)
        bank = bank[torch.from_numpy(idx)]
    return bank.to(device)


def done_keys(csv_path):
    if not csv_path.exists():
        return set()
    with csv_path.open(encoding='utf8') as f:
        return {(r['config_id'], r['category'], r['seed'], r['subset']) for r in csv.DictReader(f)}


FIELDS = ['config_id', 'dataset', 'category', 'seed', 'subset', 'backbone', 'res', 'k', 'layers', 'mask', 'rot',
          'coreset', 'fp16', 'weights', 'n_refs', 'bank_size', 'n_cal', 'n_good', 'n_bad', 'auroc', 'threshold',
          'recall', 'recall_cp_lo', 'recall_cp_hi', 'fa', 'fa_cp_lo', 'fa_cp_hi', 'oracle_recall_at_5fa',
          'oracle_fa', 'pixel_auroc', 'vram_peak_mb', 'p50_ms', 'p95_ms', 'bank_s', 'git_commit', 'finished_utc',
          'timing_scope', 'cached_score_p50_ms', 'cached_score_p95_ms']


def run(a):
    import torch
    device = 'cuda' if torch.cuda.is_available() and not a.cpu else 'cpu'
    torch.manual_seed(0)
    if a.threads:
        torch.set_num_threads(a.threads)
    sync = torch.cuda.synchronize if device == 'cuda' else (lambda: None)
    split = None
    if a.dataset == 'visa':
        split = json.loads(Path(a.split_file).read_text(encoding='utf8'))
        fresh = make_visa_split(EXP / 'splits' / 'visa_1cls.csv', split['seed'])
        assert fresh == split, 'split file does not match its deterministic regeneration'
    elif a.subset != 'all':
        raise SystemExit('MVTec / MVTec AD 2 have no tune/report split: Phase B uses --subset all with a FROZEN config')
    cats = a.categories or {'visa': VISA_CATEGORIES, 'mvtec': MVTEC_CATEGORIES}.get(a.dataset) or \
        sorted(p.name for p in Path(a.data_root).iterdir() if p.is_dir())
    out_csv = Path(a.out)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    finished = done_keys(out_csv)
    try:
        commit = subprocess.check_output(['git', '-C', str(EXP), 'rev-parse', 'HEAD'], text=True).strip()
    except Exception:
        commit = 'unknown'
    model = Backbone(a.backbone, a.res, a.layers, a.weights, a.fp16 and device == 'cuda', device)
    for k in a.k:
        k = 'full' if k == 'full' else int(k)
        cid = config_id(a, k)
        for cat in cats:
            for seed in a.seeds:
                key = (cid, cat, str(seed), a.subset)
                if key in finished:
                    print('skip', key, flush=True)
                    continue
                if a.dataset == 'visa':
                    train, cal, test = load_visa(a.data_root, cat, split, a.subset)
                elif a.dataset == 'mvtec':
                    train, cal, test = load_mvtec(a.data_root, cat, a.subset)
                else:
                    train, cal, test = load_mvtec_ad2(a.data_root, cat, a.subset)
                if a.limit:  # debug: first limit/2 of each label
                    test = [t for t in test if t.label][:a.limit // 2] + [t for t in test if not t.label][:a.limit // 2]
                if cal is None:
                    refs, cal = reference_and_calibration(train, k, seed)
                else:  # AD2: calibration from validation/good, all train usable as references
                    refs = train if k == 'full' else train[seed * k:(seed + 1) * k]
                if len(cal) < 20:
                    print(f'WARNING {cat}: only {len(cal)} held-out normals for the threshold', flush=True)
                if device == 'cuda':
                    torch.cuda.empty_cache()
                    torch.cuda.reset_peak_memory_stats()
                t0 = time.perf_counter()
                angles = rotation_angles(a.rot)
                bank = build_bank(model, refs, angles, a.coreset if k == 'full' else 0, device, seed, a.fp16)
                bank_s = time.perf_counter() - t0
                masking = use_mask(a, a.dataset, cat)
                for it in test[:a.warmup]:  # warm-up (not timed, not scored)
                    model(read_rgb(it.path))
                cal_scores, _, _, _ = score_items(model, cal, bank, masking, False, 0, sync)
                has_masks = any(it.mask for it in test)
                s, times, ps, py = score_items(model, test, bank, masking, has_masks and not a.no_pixel,
                                               a.pixel_side, sync)
                y = np.array([it.label for it in test], bool)
                thr = threshold_from_normals(cal_scores, a.pct)
                flag = s > thr
                caught, n_bad = int(flag[y].sum()), int(y.sum())
                fas, n_good = int(flag[~y].sum()), int((~y).sum())
                r_lo, r_hi = clopper_pearson(caught, n_bad)
                f_lo, f_hi = clopper_pearson(fas, n_good)
                o_rec, o_fa = oracle_recall_at_fa(s, y)
                pix = float('nan')
                if ps:
                    yy = np.concatenate(py)
                    if yy.any() and not yy.all():
                        pix = float(roc_auc_score(yy, np.concatenate(ps).astype(np.float32)))
                row = dict(config_id=cid, dataset=a.dataset, category=cat, seed=seed, subset=a.subset,
                           backbone=a.backbone, res=a.res, k=k, layers=a.layers, mask=int(masking), rot=a.rot,
                           coreset=a.coreset if k == 'full' else 0, fp16=int(a.fp16), weights=a.weights,
                           n_refs=len(refs), bank_size=int(bank.shape[0]), n_cal=len(cal), n_good=n_good,
                           n_bad=n_bad, auroc=float(roc_auc_score(y, s)), threshold=thr,
                           recall=caught / max(n_bad, 1), recall_cp_lo=r_lo, recall_cp_hi=r_hi,
                           fa=fas / max(n_good, 1), fa_cp_lo=f_lo, fa_cp_hi=f_hi, oracle_recall_at_5fa=o_rec,
                           oracle_fa=o_fa, pixel_auroc=pix,
                           vram_peak_mb=(torch.cuda.max_memory_allocated() / 2**20) if device == 'cuda' else float('nan'),
                           p50_ms=float(np.percentile(times, 50)), p95_ms=float(np.percentile(times, 95)),
                           bank_s=bank_s, git_commit=commit,
                           finished_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
                row['timing_scope'] = 'uncached decode+encoder+mask+search' if not getattr(model, 'is_cached', False) else 'cached feature transfer+mask+search; not end-to-end latency'
                if getattr(model, 'is_cached', False):
                    row['cached_score_p50_ms'], row['cached_score_p95_ms'] = row['p50_ms'], row['p95_ms']
                    row['p50_ms'] = row['p95_ms'] = float('nan')
                sdir = out_csv.parent / 'scores' / cid
                sdir.mkdir(parents=True, exist_ok=True)
                np.savez_compressed(sdir / f'{cat}_seed{seed}_{a.subset}.npz', scores=s, labels=y, cal_scores=cal_scores,
                                    keys=np.array([it.key for it in test]), times_ms=times)
                new = not out_csv.exists()
                with out_csv.open('a', newline='', encoding='utf8') as f:
                    w = csv.DictWriter(f, FIELDS)
                    if new:
                        w.writeheader()
                    w.writerow(row)
                with (out_csv.parent / 'configs_tried.jsonl').open('a', encoding='utf8') as f:
                    f.write(json.dumps({'command': subprocess.list2cmdline(sys.argv), **row}) + '\n')
                print(f"{cat} k={k} seed={seed} {a.subset}: AUROC {row['auroc']:.4f} recall {row['recall']:.3f} "
                      f"FA {row['fa']:.3f} oracle {o_rec:.3f} pix {pix:.4f} p95 {row['p95_ms']:.0f} ms "
                      f"VRAM {row['vram_peak_mb']:.0f} MB", flush=True)
                del bank


def summarize(csv_path):
    rows = list(csv.DictReader(open(csv_path, encoding='utf8')))
    groups = {}
    for r in rows:
        groups.setdefault((r['config_id'], r['subset']), {}).setdefault(r['category'], []).append(float(r['auroc']))
    for (cid, subset), cats in groups.items():
        seeds = min(len(v) for v in cats.values())
        per_seed = np.array([[v[i] for v in cats.values()] for i in range(seeds)])  # seeds x categories
        macro = per_seed.mean(1)
        print(f'{cid} [{subset}] {len(cats)} cats, {seeds} seeds: macro AUROC {100 * macro.mean():.1f} '
              f'+- {100 * macro.std():.1f}  ' + ' '.join(f'{c}={100 * np.mean(v):.1f}' for c, v in cats.items()))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--dataset', default='visa', choices=['visa', 'mvtec', 'mvtec_ad2'])
    p.add_argument('--data-root', default=str(ROOT / 'artifacts' / 'visa-download' / 'extracted'))
    p.add_argument('--categories', nargs='*')
    p.add_argument('--backbone', default='dinov2_vits14', choices=['dinov2_vits14', 'dinov2_vitb14'])
    p.add_argument('--weights', default='hub', choices=['hub', 'timm', 'random'],
                   help='hub = torch.hub facebookresearch/dinov2 (exact AnomalyDINO); timm = HF lvd142m weights')
    p.add_argument('--res', type=int, default=448)
    p.add_argument('--k', nargs='+', default=['8'], help='8 16 full')
    p.add_argument('--seeds', nargs='+', type=int, default=[0, 1, 2])
    p.add_argument('--layers', default='last', help="last | mid+last | comma list of 0-based blocks")
    p.add_argument('--mask', default='auto', choices=['auto', 'on', 'off'])
    p.add_argument('--rot', type=int, default=45, help='rotation step for references; 0 = none (45 = AnomalyDINO)')
    p.add_argument('--coreset', type=float, default=0.1, help='coreset ratio, used for k=full only')
    p.add_argument('--fp16', action='store_true')
    p.add_argument('--pct', type=float, default=96.0)
    p.add_argument('--subset', default='tune', choices=['tune', 'report', 'all'])
    p.add_argument('--split-file', default=str(EXP / 'splits' / 'visa_split.json'))
    p.add_argument('--out', default=str(EXP / 'results' / 'phaseA.csv'))
    p.add_argument('--pixel-side', type=int, default=256, help='pixel AUROC at this shorter side (0 = full res)')
    p.add_argument('--no-pixel', action='store_true')
    p.add_argument('--warmup', type=int, default=3)
    p.add_argument('--limit', type=int, default=0, help='debug: only the first N test images')
    p.add_argument('--threads', type=int, default=4)
    p.add_argument('--cpu', action='store_true')
    p.add_argument('--make-split', action='store_true', help='(re)write the split file and exit')
    p.add_argument('--summarize', action='store_true', help='print macro AUROC mean+-std over seeds and exit')
    a = p.parse_args(argv)
    if a.make_split:
        Path(a.split_file).write_text(json.dumps(make_visa_split(EXP / 'splits' / 'visa_1cls.csv'), indent=1) + '\n',
                                      encoding='utf8')
        return
    if a.summarize:
        return summarize(a.out)
    run(a)


if __name__ == '__main__':
    main()
