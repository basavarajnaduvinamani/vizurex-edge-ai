"""Synthetic checks for the Phase A runner (no weights, no dataset). Run: python -m pytest experiments/2026-12-28-accuracy/tests -q"""
import json
from pathlib import Path
import sys

import numpy as np
import pytest
from scipy.stats import beta

EXP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EXP))
import run_phaseA as R  # noqa: E402


def test_mean_top1p_matches_anomalydino():
    d = np.arange(1000, dtype=float)
    assert R.mean_top1p(d) == pytest.approx(np.mean(np.arange(990, 1000)))  # top int(1000*0.01)=10
    assert R.mean_top1p(np.array([0.1, 0.7, 0.3])) == 0.7  # < 100 patches -> max
    full = np.zeros(1024); full[:5] = 1.0  # masked-out patches stay 0 and count in N
    assert R.mean_top1p(full) == pytest.approx(0.5)  # top 10 = five 1s + five 0s


def test_background_mask_foreground_and_flip():
    rng = np.random.default_rng(0)
    grid = (20, 20)
    fg = np.zeros(grid, bool); fg[5:15, 5:15] = True  # centred object
    feats = rng.normal(0, 0.1, (400, 16)).astype(np.float32)
    feats[fg.ravel(), 0] += 30.0  # strong first principal direction
    m = R.background_mask(feats, grid).reshape(grid)
    assert m[fg].all()  # object kept whatever the PCA sign
    assert m[~fg].mean() < 0.2  # background mostly dropped (dilation along rows only)
    assert not m[:, 0].any() and not m[0, :].any()
    feats2 = feats.copy(); feats2[:, 0] *= -1  # sign flip of the component gives the same mask
    assert (R.background_mask(feats2, grid).reshape(grid) == m).all()


def test_threshold_rule_and_flags():
    cal = np.arange(100, dtype=float)
    assert R.threshold_from_normals(cal) == pytest.approx(np.percentile(cal, 96))
    assert R.threshold_from_normals(cal, 96) == pytest.approx(95.04)


def test_clopper_pearson():
    lo, hi = R.clopper_pearson(90, 100)
    assert lo == pytest.approx(beta.ppf(0.025, 90, 11)) and hi == pytest.approx(beta.ppf(0.975, 91, 10))
    assert lo < 0.9 < hi and 0.82 < lo < 0.84
    assert R.clopper_pearson(0, 50)[0] == 0.0 and R.clopper_pearson(50, 50)[1] == 1.0


def test_oracle_recall_at_fa():
    good = np.arange(100, dtype=float)  # 5 normals may exceed t -> t = 94
    bad = np.array([93.5, 94.5, 200, 300])
    s = np.r_[good, bad]; y = np.r_[np.zeros(100), np.ones(4)]
    rec, fa = R.oracle_recall_at_fa(s, y)
    assert fa == pytest.approx(0.05) and rec == pytest.approx(0.75)


def test_split_deterministic_and_disjoint(tmp_path):
    a = R.make_visa_split(EXP / 'splits' / 'visa_1cls.csv')
    b = R.make_visa_split(EXP / 'splits' / 'visa_1cls.csv')
    assert a == b
    committed = json.loads((EXP / 'splits' / 'visa_split.json').read_text(encoding='utf8'))
    assert committed == a
    for cat, e in a['categories'].items():
        assert not set(e['tune']) & set(e['report'])
        assert abs(len(e['tune']) - len(e['report'])) <= 1
        assert sum('Anomaly' in p for p in e['tune']) == sum('Anomaly' in p for p in e['report'])  # stratified
    assert R.make_visa_split(EXP / 'splits' / 'visa_1cls.csv', seed=1) != a


def test_references_and_calibration_disjoint():
    names = [f'{i:04d}.JPG' for i in range(500)]
    for k in (8, 16):
        for seed in (0, 1, 2):
            refs, cal = R.reference_and_calibration(names, k, seed)
            assert refs == names[seed * k:(seed + 1) * k] and len(cal) == 90  # floor(0.2 * 452)
            assert not set(refs) & set(cal) and all(c not in names[:48] for c in cal)
    assert R.reference_and_calibration(names, 8, 0)[1] == R.reference_and_calibration(names, 16, 2)[1]
    refs, cal = R.reference_and_calibration(names, 'full', 0)
    assert len(refs) == 410 and sorted(refs + cal) == names
    with pytest.raises(ValueError):
        R.reference_and_calibration(names, 32, 1)


def test_cosine_nn_matches_faiss_formula():
    torch = pytest.importorskip('torch')
    g = torch.Generator().manual_seed(0)
    bank = torch.nn.functional.normalize(torch.randn(5000, 32, generator=g), dim=-1)
    q = torch.randn(50, 32, generator=g)
    d = R.nn_cosine_distance(q, bank, chunk=777)
    qn = torch.nn.functional.normalize(q, dim=-1)
    l2 = torch.cdist(qn, bank).pow(2).min(1).values / 2  # AnomalyDINO: faiss squared L2 / 2
    assert torch.allclose(d, l2, atol=1e-5)


def test_greedy_coreset_covers_clusters():
    rng = np.random.default_rng(0)
    centres = rng.normal(0, 10, (5, 16))
    x = np.concatenate([c + rng.normal(0, 0.01, (200, 16)) for c in centres]).astype(np.float32)
    idx = R.greedy_coreset(x, 5 / 1000, proj_dim=16)
    assert len(idx) == 5 and len({i // 200 for i in idx}) == 5


def test_rotation_angles():
    assert R.rotation_angles(0) == (0,)
    assert R.rotation_angles(45) == (0, 45, 90, 135, 180, 225, 270, 315)
    assert len(R.rotation_angles(30)) == 12
