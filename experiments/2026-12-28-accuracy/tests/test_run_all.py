"""run_all.py: selection rule, freeze-before-score ordering, results schema. Synthetic only; no model/data."""
import json, sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import run_all as RA


def rows_for(cid, res, k, means, seeds=(0, 1, 2), backbone='dinov2_vits14', fp16='0'):
    out = []
    for cat, m in means.items():
        for s in seeds:
            out.append(dict(config_id=cid, dataset='visa', category=cat, seed=str(s), subset='tune', backbone=backbone,
                            res=str(res), k=str(k), layers='last', rot='45', coreset='0', fp16=fp16,
                            n_refs=str(k if k != 'full' else 999), auroc=str(m), recall='.8', recall_cp_lo='.6',
                            fa='.04', fa_cp_hi='.1', n_good='50', n_bad='50'))
    return out


def grid(v, **over):
    d = {c: v for c in RA.VISA_CATEGORIES}; d.update(over); return d


def test_selection_rule_eligibility_and_a3_override():
    k8 = RA.config_id('dinov2_vits14', 448, 8); k16 = RA.config_id('dinov2_vits14', 448, 16)
    a3 = RA.config_id('dinov2_vits14', 672, 16)
    rows = rows_for(k8, 448, 8, grid(.92)) + rows_for(k16, 448, 16, grid(.95, macaroni2=.90, pcb1=.90, capsules=.97))
    rows += rows_for(a3, 672, 16, {'macaroni2': .93, 'capsules': .99})          # capsules base >= .95 -> no override
    rows += rows_for(a3, 672, 16, {'pcb1': .99}, seeds=(0, 1))                   # incomplete seeds -> ineligible
    rows += rows_for('fullshot', 448, 'full', {'candle': .99})                   # incomplete A2b arm
    rows += rows_for('vitb', 448, 16, grid(.99), backbone='dinov2_vitb14', fp16='1')  # latency-ineligible
    c = RA.select(rows, {'dinov2_vitb14'})
    assert [(x['k'], x['overrides']) for x in c] == [('16', ['macaroni2']), ('16', []), ('8', [])]
    assert c[0]['macro'] == pytest.approx(c[1]['macro'] + .03 / 12)
    # override that does not improve is rejected
    rows2 = [r for r in rows if not (r['config_id'] == a3 and r['category'] == 'macaroni2')]
    rows2 += rows_for(a3, 672, 16, {'macaroni2': .89})
    assert all(not x['overrides'] for x in RA.select(rows2, {'dinov2_vitb14'}))
    # tie on macro -> fewer references first
    t = RA.select(rows_for(k8, 448, 8, grid(.93)) + rows_for(k16, 448, 16, grid(.93)))
    assert t[0]['k'] == '8'
    assert RA.gate_cid(dict(c[1], fp16=False)) == 'dinov2_vits14_448_k16_last_r45_fp16False'


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    exp = tmp_path / 'exp'; res = exp / 'results'; res.mkdir(parents=True)
    (exp / 'CONFIG.json').write_text('{"version":"v1"}'); (exp / 'CONFIG.sha256').write_text('abc\n')
    monkeypatch.setattr(RA, 'EXP', exp); monkeypatch.setattr(RA, 'RES', res)
    monkeypatch.setenv('VISUREX_DINOV2_SOURCE', 'x'); monkeypatch.setenv('TORCH_HOME', 'y')
    ev = []
    monkeypatch.setattr(RA, 'step_a3', lambda a, dry: ev.append('a3'))
    monkeypatch.setattr(RA, 'step_select_and_freeze', lambda a, dry: ev.append('freeze') or 'written')
    monkeypatch.setattr(RA, 'push', lambda b: ev.append('push'))
    monkeypatch.setattr(RA, 'call', lambda cmd, cwd=None: ev.append(Path(str(cmd[1])).name))
    data = tmp_path / 'visa'; data.mkdir()
    return tmp_path, ev, data


def test_freeze_committed_before_any_phaseB_scoring(sandbox, monkeypatch):
    tmp, ev, data = sandbox
    state = {'s': 'written'}
    monkeypatch.setattr(RA, 'freeze_state', lambda: state['s'])
    def commit(files, msg):
        ev.append('commit:' + msg.split()[0]); state['s'] = 'committed'; return 'deadbeef'
    monkeypatch.setattr(RA, 'commit', commit)
    monkeypatch.setattr(RA.subprocess, 'run', lambda *a, **k: type('R', (), dict(stdout='h', returncode=0))())
    RA.main(['--visa-root', str(data), '--phaseb-out', str(tmp / 'out'), '--reference-cache', str(tmp / 'rc'), '--resume'])
    assert ev.index('commit:Freeze') < ev.index('frozen_eval.py')
    assert ev[:2] == ['a3', 'freeze']
    assert (RA.RES / 'STATUS').read_text().count('\n') == 1


def test_failed_freeze_commit_aborts_before_scoring(sandbox, monkeypatch):
    tmp, ev, data = sandbox
    monkeypatch.setattr(RA, 'freeze_state', lambda: 'written')
    monkeypatch.setattr(RA, 'commit', lambda f, m: (_ for _ in ()).throw(RuntimeError('git commit failed')))
    with pytest.raises(RuntimeError):
        RA.main(['--visa-root', str(data), '--phaseb-out', str(tmp / 'out'), '--resume'])
    assert 'frozen_eval.py' not in ev
    monkeypatch.setattr(RA, 'commit', lambda f, m: 'h')  # commit "succeeds" but HEAD lacks CONFIG
    with pytest.raises(RuntimeError, match='Phase B aborted'):
        RA.main(['--visa-root', str(data), '--phaseb-out', str(tmp / 'out'), '--resume'])
    assert 'frozen_eval.py' not in ev


def test_results_json_schema(sandbox):
    tmp, ev, data = sandbox
    def row(seed, auroc):
        return dict(seed=seed, n_defect=10, n_good=20, auroc=auroc, threshold=.3, caught=9, recall=.9,
                    recall_cp95=[.55, .99], false_alarms=1, false_alarm_rate=.05, fa_cp95=[.001, .25],
                    oracle_recall_at_5fa=.95, oracle_fa=.05, point_bar_pass=True,
                    per_defect_type={'crack': dict(caught=4, n=5, recall=.8, cp95=[.3, .99])})
    for ds, cat in [('mvtec', 'screw'), ('visa', 'macaroni2')]:
        d = tmp / 'out' / 'abc' / ds / cat; d.mkdir(parents=True)
        (d / 'result.json').write_text(json.dumps(dict(complete=True, rows=[row(s, .9 + s / 100) for s in range(3)])))
    (tmp / 'out/abc/mvtec/screw/pixels.json').write_text(json.dumps(dict(scope='256px', rows=[
        dict(seed=s, pixel_auroc=.97, pixel_aupro=.9) for s in range(3)])))
    r = RA.write_results(tmp / 'out', 'abc', freeze_commit='f00', now='T')
    RA.validate(r, RA.SCHEMA)
    m = r['datasets']['mvtec']
    assert m['status'] == 'PARTIAL' and 'bottle' in m['categories_missing']
    e = m['categories']['screw']
    assert e['oracle_recall_at_5fa']['label'].startswith('ORACLE') and e['aupro']['mean'] == pytest.approx(.9)
    assert e['recall_at_threshold']['per_seed'][0]['cp95'] == [.55, .99] and e['n_defect'] == 10
    assert r['datasets']['visa']['categories']['macaroni2']['pixel_auroc'] is None
    assert r['datasets']['ksdd2']['status'] == 'NOT_RUN' and m['macro']['pooled_claim_allowed'] is False
    assert json.loads((RA.RES / 'phaseB_results.json').read_text())['config_sha256'] == 'abc'
    with pytest.raises(ValueError):
        RA.validate({k: v for k, v in r.items() if k != 'freeze_commit'}, RA.SCHEMA)
