"""The production exporter and tiny test fixture both bind per-run score guards."""
import json
from html.parser import HTMLParser

from fastapi.testclient import TestClient
from app.main import app
from app.visurex_app.reviewer import demo_pack
from app.visurex_app.routes.reviewer import parity_scores


def test_exporter_recorded_score_schema(monkeypatch,tmp_path):
    (tmp_path/'model').mkdir()
    (tmp_path/'model/parity.json').write_text(json.dumps({'rows':[{'sample':'a','recorded_score':.25}]}),encoding='utf-8')
    monkeypatch.setattr(demo_pack,'PACK_DIR',tmp_path)
    assert parity_scores()=={'a':.25}


def test_legacy_fixture_schema_preserves_zero(monkeypatch,tmp_path):
    (tmp_path/'model').mkdir()
    (tmp_path/'model/parity.json').write_text(json.dumps({'rows':[{'sample':'a','recorded':0.0}]}),encoding='utf-8')
    monkeypatch.setattr(demo_pack,'PACK_DIR',tmp_path)
    assert parity_scores()=={'a':0.0}


def test_real_demo_binds_the_exported_recorded_score():
    class Panel(HTMLParser):
        values=[]
        def handle_starttag(self,tag,attributes):
            attrs=dict(attributes)
            if tag=='div' and 'data-live' in attrs:self.values.append(attrs)
    pack=demo_pack.load_pack();sample=pack.piece('p1')
    expected=parity_scores()[sample['id']]
    response=TestClient(app).get('/try?step=5&piece=p1')
    assert response.status_code==200
    parser=Panel();parser.feed(response.text)
    assert len(parser.values)==1
    assert parser.values[0].get('data-recorded') is not None
    assert float(parser.values[0]['data-recorded'])==expected
