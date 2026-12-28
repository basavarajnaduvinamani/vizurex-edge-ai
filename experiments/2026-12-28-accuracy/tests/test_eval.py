"""Frozen evaluation safety and localization definitions; synthetic data only."""
from pathlib import Path
import sys,json,hashlib
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import frozen_eval as F
import pixel_metrics as P
import freeze_candidate as FC

def test_perfect_localization_and_tie_baseline():
    gt=np.zeros((12,12),bool);gt[3:6,3:6]=True
    good=np.zeros_like(gt)
    r=P.metrics([gt.astype(float),good.astype(float)],[gt,good])
    assert r['pixel_auroc']==1 and r['pixel_aupro']==pytest.approx(1)
    tied=P.metrics([np.zeros_like(gt,float),np.zeros_like(gt,float)],[gt,good])
    assert tied['pixel_auroc']==.5 and tied['pixel_aupro']==pytest.approx(.15)

def test_regions_are_equally_weighted_not_weighted_by_area():
    gt=np.zeros((12,12),bool);gt[3:9,3:9]=True;gt[0,0]=True
    score=np.zeros_like(gt,float);score[3:9,3:9]=1
    r=P.metrics([score],[gt])
    assert r['n_regions']==2 and r['pixel_aupro']==pytest.approx(.575)

def test_saved_image_is_not_scored_twice(tmp_path,monkeypatch):
    calls=[]
    def once(*args):calls.append(1);return np.array([.2,.3,.4]),np.ones((3,2,2)),7.
    monkeypatch.setattr(F,'score_groups',once)
    item=F.R.Item('/not-read.png',1,key='sample.png')
    a=F.record_images(None,[],[item],False,tmp_path,'TEST')
    b=F.record_images(None,[],[item],False,tmp_path,'TEST')
    assert len(calls)==1 and np.array_equal(a[0]['scores'],b[0]['scores'])

def test_uncertain_inflight_image_blocks_inference(tmp_path,monkeypatch):
    item=F.R.Item('/not-read.png',1,key='sample.png')
    stem=hashlib.sha256(item.key.encode()).hexdigest()
    (tmp_path/(stem+'.inflight.json')).write_text('{}')
    def forbidden(*args):raise AssertionError('must not infer')
    monkeypatch.setattr(F,'score_groups',forbidden)
    with pytest.raises(RuntimeError,match='do not silently repeat'):F.record_images(None,[],[item],False,tmp_path,'TEST')

def test_freeze_checksum_failure_prevents_git_or_model_calls(tmp_path,monkeypatch):
    config=tmp_path/'CONFIG.json';config.write_text('{}');config.with_suffix('.sha256').write_text('bad')
    def forbidden(*args,**kwargs):raise AssertionError('must not continue')
    monkeypatch.setattr(F.subprocess,'check_output',forbidden)
    with pytest.raises(RuntimeError,match='checksum mismatch'):F.verify_freeze(config)

def test_incomplete_candidate_cannot_reach_latency_or_freeze(tmp_path,monkeypatch):
    import argparse
    exp=tmp_path/'experiment';(exp/'results').mkdir(parents=True)
    (exp/'results/phaseA.csv').write_text('config_id,subset,category,seed\n')
    support=tmp_path/'selection.json';support.write_text('{}')
    monkeypatch.setattr(FC.R,'ROOT',tmp_path);monkeypatch.setattr(FC.R,'EXP',exp)
    def forbidden(*args,**kwargs):raise AssertionError('must not construct model')
    monkeypatch.setattr(FC.R,'Backbone',forbidden)
    args=argparse.Namespace(k='full',selection_report=support,overrides=None,backbone='dinov2_vits14',res=448,layers='last',rot=0,fp16=False,coreset=.1)
    with pytest.raises(RuntimeError,match='no partial-arm selection'):FC.main(args)
    assert not (exp/'CONFIG.json').exists()

def test_partial_ad2_acquisition_and_fullshot_sparse_data_are_rejected(tmp_path,monkeypatch):
    exp=tmp_path/'experiment';(exp/'acquisition').mkdir(parents=True)
    monkeypatch.setattr(F.R,'EXP',exp)
    receipt=exp/'acquisition/can.json'
    receipt.write_text(json.dumps(dict(complete=False,category='can')))
    with pytest.raises(RuntimeError,match='incomplete'):F.verify_ad2_receipt(tmp_path,'can',16)
    receipt.write_text(json.dumps(dict(complete=True,category='can',train_limit=48,files=[])))
    with pytest.raises(RuntimeError,match='not full-shot'):F.verify_ad2_receipt(tmp_path,'can','full')
    with pytest.raises(RuntimeError,match='no retained files'):F.verify_ad2_receipt(tmp_path,'can',16)

def test_owner_gate_reuses_measurements_without_changing_original(tmp_path,monkeypatch):
    monkeypatch.setattr(FC.R,'ROOT',tmp_path)
    path=tmp_path/'latency100_sample.json';cases=[dict(ms=200+i) for i in range(100)]
    raw=json.dumps(dict(n=100,cases=cases,p50_ms=249.5,p95_ms=294.05,bar_ms=150,pass_latency=False))
    path.write_text(raw)
    reused=FC.reused_gate(path,'sample',1000)
    assert reused['pass_latency'] and reused['measurement_reused']
    assert reused['original_bar_ms']==150 and not reused['original_pass_latency']
    assert path.read_text()==raw and reused['p95_ms']==294.05
    with pytest.raises(RuntimeError,match='another candidate'):FC.reused_gate(path,'other',1000)
