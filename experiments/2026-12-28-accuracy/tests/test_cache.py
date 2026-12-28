"""Cache persistence and raw-block combination; no pretrained weights/GPU."""
import json
from pathlib import Path
import sys
import numpy as np
import torch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import run_cached as C

def test_raw_fp16_blocks_reconstruct_official_float_combination(tmp_path):
    rgb=np.zeros((8,8,3),np.uint8)
    raw=np.random.default_rng(7).normal(size=(2,4,8)).astype(np.float16)
    p=tmp_path/(C.image_key(rgb)+'.npy');np.save(p,raw)
    p.with_suffix('.json').write_text(json.dumps(dict(grid=[2,2])))
    class Base:device='cpu';fp16=True;torch=torch
    model=C.CachedBackbone(Base(),tmp_path,'mid+last')
    features,last,grid=model(rgb)
    expected=torch.stack([torch.nn.functional.normalize(torch.from_numpy(x).float(),dim=-1) for x in raw]).mean(0)
    assert torch.equal(features,expected)
    assert torch.equal(last,torch.from_numpy(raw[-1]).float()) and grid==(2,2)

def test_cache_miss_never_silently_runs_another_forward(tmp_path):
    class Base:device='cpu';fp16=False;torch=torch
    model=C.CachedBackbone(Base(),tmp_path,'last')
    import pytest
    with pytest.raises(RuntimeError,match='refusing hidden forward'):model(np.zeros((8,8,3),np.uint8))

def test_interrupted_coreset_resumes_identical_selection(tmp_path,monkeypatch):
    import pytest
    raw=np.random.default_rng(4).normal(size=(400,16)).astype(np.float32)
    expected=C.R.greedy_coreset(raw,.1,proj_dim=8,seed=7)
    monkeypatch.setenv('VISUREX_CORESET_CHECKPOINT',str(tmp_path))
    monkeypatch.setenv('VISUREX_PHASE_DEADLINE_EPOCH','0')
    with pytest.raises(TimeoutError):C.R.greedy_coreset(raw,.1,proj_dim=8,seed=7)
    assert len(list(tmp_path.glob('*.npz')))==1
    monkeypatch.delenv('VISUREX_PHASE_DEADLINE_EPOCH')
    actual=C.R.greedy_coreset(raw,.1,proj_dim=8,seed=7)
    assert np.array_equal(actual,expected)
