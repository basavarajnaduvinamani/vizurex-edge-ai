"""New exploratory runner selection and interruption guards; no real inference."""
import json,sys
from pathlib import Path
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import extra_cd as E

def test_timing_order_and_no_sample_repetition():
    items=[E.R.Item('/not-read',0,key=f'{i:03}') for i in range(159,-1,-1)]
    warm,timed=E.timing_items(items)
    assert [i.key for i in warm]==[f'{i:03}' for i in range(20)]
    assert [i.key for i in timed]==[f'{i:03}' for i in range(20,120)]
    with pytest.raises(ValueError,match='refuse repetition'):E.timing_items(items[:119])

def test_macro_refuses_partial_fixed_category_set():
    rows=[dict(category=c,k=8,status='DONE',image_auroc=.8) for c in E.CATEGORIES]
    assert E.macros(rows)['8']['image_auroc']==.8
    assert E.macros(rows[:-1])['8']['image_auroc'] is None
    assert E.macros(rows[:-1])['8']['status']=='NOT RUN'

def test_incomplete_cpu_timing_has_no_latency_headline():
    rows=[dict(phase='TIMED',ms=10) for _ in range(99)]
    r=E.cpu_summary({},rows,False)
    assert r['n_timed']==99 and r['status']=='NOT RUN' and r['p50_ms'] is None

def test_completed_image_is_not_scored_again(tmp_path,monkeypatch):
    path=tmp_path/'test.jsonl';path.write_text(json.dumps(dict(key='sample',label=0,score=.2))+'\n')
    def forbidden(*a,**kw):raise AssertionError('duplicate scoring')
    monkeypatch.setattr(E.R,'score_items',forbidden)
    values=E.score_saved(None,None,[E.R.Item('/not-read',0,key='sample')],False,path,1.)
    assert values.tolist()==[.2]

def test_uncertain_image_stops_instead_of_silently_repeating(tmp_path,monkeypatch):
    path=tmp_path/'test.jsonl';path.with_suffix('.inflight.json').write_text(json.dumps(dict(key='sample')))
    def forbidden(*a,**kw):raise AssertionError('must not score')
    monkeypatch.setattr(E.R,'score_items',forbidden)
    with pytest.raises(RuntimeError,match='no silent repeat'):
        E.score_saved(None,None,[E.R.Item('/not-read',0,key='sample')],False,path,float('inf'))
