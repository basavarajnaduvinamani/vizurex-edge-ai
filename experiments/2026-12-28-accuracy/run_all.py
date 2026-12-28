"""LEAN MODE single resumable chain (T-ACC): A3 rows -> selection -> freeze -> commit -> Phase B -> results.

Order is fixed and every step is idempotent (re-running skips finished work):
  1. A3: remaining 672px rows (A3_PLAN.json categories, k16, seeds 0/1/2) through run_cached.py (skips done rows).
  2. Selection (PROTOCOL.md): only complete 12-category x 3-seed VisA T grids are eligible; latency-ineligible
     (ViT-B FP16, results/gates/vitb_fp16_encoder*.json) and incomplete arms (A2b) are excluded. Winner = highest
     VisA T macro image AUROC; tie -> smaller latency (proxy before the gate: fewer references). A3 enters only as the
     per-category res=672 override that freeze_candidate.py already accepts (base T mean < .95, 3 complete seeds,
     strictly higher T mean). Candidates are tried in that order through freeze_candidate.py's 100-image
     uncached latency gate (p50/p95 <= 150 ms); first pass is frozen. A failed gate is never rerun.
  3. freeze_candidate.py writes CONFIG.json + CONFIG.sha256 + PREDICTIONS.md; this script appends tune-half tables.
  4. git commit of the freeze BEFORE any Phase B scoring; abort if the commit fails or HEAD differs.
  5. Phase B once each via frozen_eval.py: VisA report half H, MVTec AD (DEVELOPMENT), KSDD2 (DEVELOPMENT),
     MVTec AD 2 test_public for scenes present locally (PARTIAL). pixel_metrics.py on saved maps (no inference).
  6. results/phaseB_results.json (schema results/phaseB_schema.json) + results/STATUS; commit+push after each dataset.

Heavy work runs through the existing CLIs (subprocess) so GPU memory is released between steps.
"""
import argparse, csv, glob, hashlib, json, os, subprocess, sys, time
from pathlib import Path

EXP = Path(__file__).resolve().parent
ROOT = EXP.parents[1]
RES = EXP / 'results'
VISA_CATEGORIES = ['candle', 'capsules', 'cashew', 'chewinggum', 'fryum', 'macaroni1', 'macaroni2',
                   'pcb1', 'pcb2', 'pcb3', 'pcb4', 'pipe_fryum']
MVTEC_CATEGORIES = ['bottle', 'cable', 'capsule', 'carpet', 'grid', 'hazelnut', 'leather', 'metal_nut', 'pill',
                    'screw', 'tile', 'toothbrush', 'transistor', 'wood', 'zipper']
A3_ALLOWED = ['macaroni2', 'pcb1', 'pcb2', 'pcb3', 'pcb4', 'capsules']  # same list as freeze_candidate.py
LABELS = {'visa': 'H (report half; seen by older baselines, not used for selection)',
          'mvtec': 'DEVELOPMENT (previously seen)', 'ksdd2': 'DEVELOPMENT (previously seen)',
          'mvtec_ad2': 'PARTIAL (test_public, locally present scenes only)'}
PHASEB_ORDER = ['visa', 'mvtec', 'ksdd2', 'mvtec_ad2']

SCHEMA = {
    '$schema': 'https://json-schema.org/draft/2020-12/schema',
    'title': 'T-ACC phaseB_results.json',
    'type': 'object',
    'required': ['version', 'config_sha256', 'freeze_commit', 'code_commit', 'run_all_sha256', 'generated_utc',
                 'datasets', 'headline_rule', 'oracle_note'],
    'properties': {
        'version': {'type': 'string'}, 'config_sha256': {'type': 'string'},
        'freeze_commit': {'type': 'string', 'description': 'commit that added CONFIG.json (before any Phase B)'},
        'code_commit': {'type': 'string', 'description': 'HEAD when this file was written'},
        'run_all_sha256': {'type': 'string'}, 'generated_utc': {'type': 'string'},
        'headline_rule': {'type': 'string'}, 'oracle_note': {'type': 'string'},
        'datasets': {'type': 'object', 'additionalProperties': {
            'type': 'object',
            'required': ['label', 'status', 'categories', 'macro'],
            'properties': {
                'label': {'type': 'string'}, 'status': {'enum': ['COMPLETE', 'PARTIAL', 'NOT_RUN']},
                'categories_missing': {'type': 'array'},
                'categories': {'type': 'object', 'additionalProperties': {
                    'type': 'object',
                    'required': ['n_good', 'n_defect', 'image_auroc', 'recall_at_threshold', 'fa',
                                 'oracle_recall_at_5fa', 'pixel_auroc', 'aupro', 'per_defect_type', 'point_bar_pass'],
                    'properties': {
                        'n_good': {'type': 'integer'}, 'n_defect': {'type': 'integer'},
                        'image_auroc': {'$ref': '#/$defs/seeded'},
                        'recall_at_threshold': {'$ref': '#/$defs/rate'}, 'fa': {'$ref': '#/$defs/rate'},
                        'oracle_recall_at_5fa': {'type': 'object', 'required': ['label', 'per_seed', 'mean']},
                        'pixel_auroc': {'type': ['object', 'null']}, 'aupro': {'type': ['object', 'null']},
                        'per_defect_type': {'type': ['object', 'null'],
                                            'description': 'seed0 (product reference seed) recall per folder type'},
                        'point_bar_pass': {'type': 'object', 'description': 'per seed: recall>=.90 AND fa<=.05'}}}},
                'macro': {'type': 'object', 'required': ['image_auroc_mean', 'image_auroc_per_seed', 'n_categories',
                                                         'pooled_recall_seed0', 'pooled_fa_seed0',
                                                         'pooled_claim_allowed']}}}}},
    '$defs': {
        'seeded': {'type': 'object', 'required': ['mean', 'std_ddof1', 'per_seed']},
        'rate': {'type': 'object', 'required': ['per_seed', 'mean'], 'description':
                 'per_seed: list of {seed,value,count,n,cp95:[lo,hi]} at the frozen normal-only threshold'}}}


# ------------------------------------------------------------------------------------------- utilities
def log(*a):
    print('[run_all]', *a, flush=True)


def call(cmd, cwd=ROOT):
    """Run one existing CLI; non-zero exit aborts the chain (resume continues from saved state)."""
    log('RUN', ' '.join(map(str, cmd)))
    subprocess.run([str(c) for c in cmd], cwd=cwd, check=True)


def git(*args, check=True):
    return subprocess.run(['git', *args], cwd=ROOT, check=check, text=True, capture_output=True)


def push(branch):
    """Push without force; on rejection rebase on origin once and retry. Failure is reported, not fatal."""
    if git('push', 'origin', f'HEAD:{branch}', check=False).returncode == 0:
        return True
    if git('pull', '--rebase', '--autostash', 'origin', branch, check=False).returncode != 0:
        git('rebase', '--abort', check=False)
        log('PUSH FAILED (rebase conflict); commit kept locally')
        return False
    ok = git('push', 'origin', f'HEAD:{branch}', check=False).returncode == 0
    log('PUSH', 'ok' if ok else 'FAILED; commit kept locally')
    return ok


def commit(paths, message):
    paths = [str(p) for p in paths if Path(p).exists()]
    if paths:
        git('add', '--', *paths)
    r = git('commit', '-m', message, check=False)
    if r.returncode != 0 and 'nothing to commit' not in (r.stdout + r.stderr):
        raise RuntimeError('git commit failed: ' + r.stderr.strip())
    return git('rev-parse', 'HEAD').stdout.strip()


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes().replace(b'\r\n', b'\n')).hexdigest()


def write_status(line):
    (RES / 'STATUS').write_text(time.strftime('%Y-%m-%dT%H:%M:%SZ ', time.gmtime()) + line.strip() + '\n',
                                encoding='utf-8')
    log('STATUS', line)


def read_rows(csv_path):
    if not Path(csv_path).exists():
        return []
    with open(csv_path, encoding='utf8') as f:
        return list(csv.DictReader(f))


def config_id(backbone, res, k, layers='last', rot=45, fp16=False, weights='hub', coreset=0.1):
    """Same string as run_phaseA.config_id (kept import-free for --dry-run)."""
    return (f"visa_{backbone}_{res}_k{k}_L{layers}_mauto_r{rot}{'_cs' + str(coreset) if k == 'full' else ''}"
            f"{'_fp16' if fp16 else ''}_{weights}")


def gate_cid(c):
    """Same string freeze_candidate.py uses for its latency gate file."""
    ov = {'visa': {cat: {'res': 672} for cat in c['overrides']}} if c['overrides'] else {}
    return (f"{c['backbone']}_{c['res']}_k{c['k']}_{c['layers']}_r{c['rot']}_fp16{c['fp16']}"
            + ('_policy' + hashlib.sha256(json.dumps(ov, sort_keys=True).encode()).hexdigest()[:8] if ov else ''))


# ------------------------------------------------------------------------------------------- A3
def a3_plan():
    plan = json.loads((RES / 'A3_PLAN.json').read_text())
    return plan


def a3_remaining(rows, plan):
    done = {(r['config_id'], r['category'], r['seed']) for r in rows if r['subset'] == 'tune'}
    cid = config_id(plan['backbone'], plan['resolution'], plan['baseline_k'], rot=plan['rot'])
    return cid, [c for c in plan['categories'] if any((cid, c, str(s)) not in done for s in plan['seeds'])]


def step_a3(a, dry):
    plan = a3_plan()
    cid, todo = a3_remaining(read_rows(RES / 'phaseA.csv'), plan)
    log('A3', cid, 'remaining categories:', todo or 'none')
    if dry or not todo:
        return
    call([sys.executable, EXP / 'run_cached.py', '--data-root', a.visa_root, '--backbone', plan['backbone'],
          '--res', plan['resolution'], '--k', plan['baseline_k'], '--seeds', *plan['seeds'], '--layers', 'last',
          '--mask', 'auto', '--rot', plan['rot'], '--subset', 'tune', '--no-pixel', '--workers', '0',
          '--batch-size', a.a3_batch_size, '--categories', *todo])


# ------------------------------------------------------------------------------------------- selection
def _complete(rows, cats):
    keys = {(r['category'], r['seed']) for r in rows}
    return all((c, str(s)) in keys for c in cats for s in range(3))


def latency_ineligible_backbones():
    out = set()
    for p in glob.glob(str(RES / 'gates' / 'vitb_fp16_encoder*.json')):
        out.add('dinov2_vitb14')
    return out


def select(rows, ineligible_backbones=frozenset()):
    """Return candidate policies ordered by the protocol rule. Pure function (tested)."""
    tune = [r for r in rows if r['subset'] == 'tune' and r['dataset'] == 'visa']
    by = {}
    for r in tune:
        by.setdefault(r['config_id'], []).append(r)
    base, a3 = [], {}
    for cid, rs in by.items():
        r0 = rs[0]
        if int(r0['res']) != 448:
            a3[cid] = rs  # A3 arms are per-category; never a whole-grid candidate
            continue
        if r0['backbone'] in ineligible_backbones or r0['fp16'] in ('1', 'True'):
            continue
        if len(rs) != 36 or not _complete(rs, VISA_CATEGORIES):
            continue  # incomplete arm (e.g. A2b) cannot enter selection
        k = r0['k']
        means = {c: sum(float(x['auroc']) for x in rs if x['category'] == c) / 3 for c in VISA_CATEGORIES}
        base.append(dict(backbone=r0['backbone'], res=448, k=k, layers=r0['layers'], rot=int(r0['rot']),
                         fp16=False, coreset=float(r0['coreset'] or 0), base_config_id=cid, cat_means=means,
                         n_refs=int(r0['n_refs'])))
    cands = []
    for b in base:
        hid = config_id(b['backbone'], 672, b['k'], b['layers'], b['rot'])
        ov, means = {}, dict(b['cat_means'])
        for cat in A3_ALLOWED:
            hr = [r for r in a3.get(hid, []) if r['category'] == cat]
            if len(hr) != 3 or {r['seed'] for r in hr} != {'0', '1', '2'}:
                continue
            hm = sum(float(r['auroc']) for r in hr) / 3
            if b['cat_means'][cat] < .95 and hm > b['cat_means'][cat]:
                ov[cat] = hm
                means[cat] = hm
        macro0 = sum(b['cat_means'].values()) / 12
        if ov:
            cands.append(dict(b, overrides=sorted(ov), a3_config_id=hid, cat_means=means,
                              macro=sum(means.values()) / 12))
        cands.append(dict(b, overrides=[], a3_config_id=None, macro=macro0))
    # macro desc; tie -> smaller latency, proxied before the gate by fewer references and no 672 override
    cands.sort(key=lambda c: (-round(c['macro'], 12), c['n_refs'], len(c['overrides'])))
    return cands


def tune_table(rows, cand):
    """Per-category T means for the policy (seed-mean AUROC, recall, FA, CP lower bounds)."""
    out = {}
    for cat in VISA_CATEGORIES:
        cid = cand['a3_config_id'] if cat in cand['overrides'] else cand['base_config_id']
        rs = sorted([r for r in rows if r['config_id'] == cid and r['category'] == cat and r['subset'] == 'tune'],
                    key=lambda r: r['seed'])
        f = lambda k: [float(r[k]) for r in rs]
        au = f('auroc')
        out[cat] = dict(config_id=cid, auroc_mean=sum(au) / len(au),
                        auroc_std=(sum((x - sum(au) / len(au)) ** 2 for x in au) / (len(au) - 1)) ** .5,
                        recall_mean=sum(f('recall')) / len(rs), recall_cp_lo=f('recall_cp_lo'),
                        fa_mean=sum(f('fa')) / len(rs), fa_cp_hi=f('fa_cp_hi'),
                        n_good=int(rs[0]['n_good']), n_bad=int(rs[0]['n_bad']))
    return out


# ------------------------------------------------------------------------------------------- freeze
def freeze_state():
    cfg = EXP / 'CONFIG.json'
    if not cfg.exists():
        return 'absent'
    rel = cfg.relative_to(ROOT).as_posix()
    r = subprocess.run(['git', 'show', 'HEAD:' + rel], cwd=ROOT, capture_output=True)
    return 'committed' if r.returncode == 0 and r.stdout == cfg.read_bytes() else 'written'


def step_select_and_freeze(a, dry):
    state = freeze_state()
    if state != 'absent':
        log('FREEZE', state, '- selection/latency skipped (CONFIG.json exists)')
        return state
    rows = read_rows(RES / 'phaseA.csv')
    cands = select(rows, latency_ineligible_backbones())
    if not cands:
        raise RuntimeError('No eligible complete candidate')
    report = RES / 'SELECTION_owner1000.json'
    sel = dict(rule='PROTOCOL.md: VisA T macro image AUROC over complete 12-category x 3-seed grids; tie smaller '
                    'latency; A3 only as res672 per-category override when base T mean<.95 and 3-seed mean higher; '
                    'owner decision before freeze: reuse original100image gate under1000ms; preserve150msfailure',
               excluded=dict(latency=sorted(latency_ineligible_backbones()), incomplete='arms without 36 T rows'),
               candidates=[{k: v for k, v in c.items()} for c in cands], written_utc=time.strftime('%FT%TZ'))
    for i, c in enumerate(cands):
        gate = RES / 'gates' / f'latency100_{gate_cid(c)}.json'
        log(f'CANDIDATE {i}', c['base_config_id'], 'overrides', c['overrides'], 'macroT %.4f' % c['macro'],
            'gate', gate.name, 'exists' if gate.exists() else '')
    if dry:
        return 'absent'
    report.write_text(json.dumps(sel, indent=2) + '\n', encoding='utf-8')
    for c in cands:
        gate = RES / 'gates' / f'latency100_{gate_cid(c)}.json'
        if not gate.exists():
            raise RuntimeError('Owner requires saved gate reuse; missing gate '+gate.name)
        saved=json.loads(gate.read_text())
        if saved['p50_ms']>1000 or saved['p95_ms']>1000:
            log('SKIP saved gate above owner1000ms bar',gate.name)
            continue
        cmd = [sys.executable, EXP / 'freeze_candidate.py', '--data-root', a.visa_root, '--selection-report', report,
               '--backbone', c['backbone'], '--res', c['res'], '--k', c['k'], '--layers', c['layers'],
               '--rot', c['rot'], '--coreset', c['coreset'] or 0.1, '--reuse-gate', gate, '--latency-bar-ms',1000]
        if c['overrides']:
            ovp = RES / f'A3_OVERRIDES_{gate_cid(c)}.json'
            ovp.write_text(json.dumps({'visa': {cat: {'res': 672} for cat in c['overrides']}}, indent=2) + '\n')
            cmd += ['--overrides', ovp]
        call(cmd)
        if (EXP / 'CONFIG.json').exists():
            append_predictions(rows, c)
            return 'written'
    raise RuntimeError('No candidate passed the owner1000ms saved latency gate; nothing frozen')


def append_predictions(rows, cand):
    t = tune_table(rows, cand)
    lines = ['', '## Tune-half (T) expectations appended by run_all.py before commit (not H/B results)',
             f"Policy: {cand['base_config_id']} overrides(res672)={cand['overrides'] or 'none'}; "
             f"VisA T macro {cand['macro']:.4f}. Expected VisA H macro AUROC ~ {cand['macro']:.4f} (selection optimism).",
             'Pass rule per category: recall >= 90% at the frozen normal-only threshold AND FA <= 5%; '
             '95% Clopper-Pearson bounds reported for both; ORACLE recall@<=5%FA reported separately.',
             '', '|category|T AUROC mean+-std|T recall mean|recall CP lo (s0,s1,s2)|T FA mean|n_good/n_bad|',
             '|---|---|---|---|---|---|']
    for cat, v in t.items():
        lines.append(f"|{cat}|{v['auroc_mean']:.4f}+-{v['auroc_std']:.4f}|{v['recall_mean']:.3f}|"
                     + ','.join(f'{x:.3f}' for x in v['recall_cp_lo']) + f"|{v['fa_mean']:.3f}|{v['n_good']}/{v['n_bad']}|")
    m = t['macaroni2']
    lines += ['', f"- macaroni2 expected recall at frozen threshold: {m['recall_mean']:.3f} "
                  f"(T; CP lower bounds {', '.join('%.3f' % x for x in m['recall_cp_lo'])}). "
                  f"Expected pass: {'yes' if m['recall_mean'] >= .9 and m['fa_mean'] <= .05 else 'NO'}.",
              '- screw (MVTec, DEVELOPMENT): no VisA T analogue; expectation UNKNOWN, shown regardless.', '']
    with (EXP / 'PREDICTIONS.md').open('a', encoding='utf-8') as f:
        f.write('\n'.join(lines))


def step_commit_freeze(a, state, dry):
    if state == 'committed':
        return git('log', '-1', '--format=%H', '--', 'experiments/2026-12-28-accuracy/CONFIG.json').stdout.strip()
    if dry:
        log('WOULD COMMIT freeze: CONFIG.json CONFIG.sha256 PREDICTIONS.md SELECTION.json gates phaseA.csv')
        return None
    files = [EXP / 'CONFIG.json', EXP / 'CONFIG.sha256', EXP / 'PREDICTIONS.md', RES / 'SELECTION_owner1000.json',
             RES / 'phaseA.csv', RES / 'configs_tried.jsonl', RES / 'attempts.jsonl', RES / 'cache_execution',
             *Path(RES).glob('A3_OVERRIDES_*.json'), *Path(RES / 'gates').glob('latency100_*'), Path(__file__)]
    h = commit(files, 'Freeze T-ACC v1 config and predictions before Phase B')
    if freeze_state() != 'committed':
        raise RuntimeError('Freeze commit failed; Phase B aborted')
    push(a.branch)
    subprocess.run(['gh','pr','comment','11','--body',f'[codex] T-ACC FROZEN {h}\nOwner1000msbar recorded before freeze;saved gates reused,no remeasurement.AD2 omitted;production HOLD.'],cwd=ROOT,check=True)
    write_status(f'FREEZE committed {h}; Phase B next')
    return h


# ------------------------------------------------------------------------------------------- Phase B
def ksdd2_index(root, out):
    """Index CSV for frozen_eval ksdd2 (file,mask,defective). Labels from *_GT.png only; no scores."""
    if out.exists():
        return out
    import cv2
    rows = []
    for split in ('train', 'test'):
        for p in sorted((root / split).glob('*.png')):
            if p.stem.endswith('_GT'):
                continue
            m = p.with_name(p.stem + '_GT.png')
            g = cv2.imread(str(m), cv2.IMREAD_GRAYSCALE)
            if g is None:
                raise FileNotFoundError(m)
            rows.append(dict(file=f'{split}/{p.name}', mask=f'{split}/{m.name}', defective=int(g.max() > 0)))
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, ['file', 'mask', 'defective']); w.writeheader(); w.writerows(rows)
    return out


def phaseb_categories(name, root):
    if name == 'visa':
        return VISA_CATEGORIES
    if name == 'mvtec':
        return MVTEC_CATEGORIES
    if name == 'ksdd2':
        return ['ksdd2']
    return sorted(p.name for p in Path(root).iterdir() if (p / 'test_public').is_dir()) if root else []


def step_phaseb(a, digest, dry):
    roots = dict(visa=a.visa_root, mvtec=a.mvtec_root, ksdd2=a.ksdd2_root, mvtec_ad2=a.ad2_root)
    out = Path(a.phaseb_out)
    for name in PHASEB_ORDER:
        root = roots[name]
        if not root or not Path(root).exists():
            log('PHASE B', name, 'NOT RUN: root missing', root)
            continue
        cats = phaseb_categories(name, root)
        log('PHASE B', name, LABELS[name], 'categories', cats)
        if dry:
            continue
        (out / '.gitignore').parent.mkdir(parents=True, exist_ok=True)
        (out / '.gitignore').write_text('*.npz\n*.npy\n*.inflight.json\n*.tmp\n')
        cmd = [sys.executable, EXP / 'frozen_eval.py', '--config', EXP / 'CONFIG.json', '--dataset', name,
               '--data-root', root, '--categories', *cats, '--output', out, '--reference-cache', a.reference_cache]
        if name == 'ksdd2':
            cmd += ['--index', ksdd2_index(Path(root), out / 'ksdd2_index.csv')]
        call(cmd)
        if name in ('mvtec', 'mvtec_ad2'):
            for cat in cats:
                d = out / digest / name / cat
                if (d / 'result.json').exists() and not (d / 'pixels.json').exists():
                    call([sys.executable, EXP / 'pixel_metrics.py', '--directory', d, '--data-root', root])
        res = write_results(out, digest)
        files = [out / '.gitignore', RES / 'phaseB_results.json', RES / 'STATUS', RES / 'phaseB_schema.json']
        files += [p for p in (out / digest / name).rglob('*') if p.suffix in ('.json', '.csv')]
        files += [out / 'ksdd2_index.csv']
        write_status(f"PHASE B {name} {res['datasets'][name]['status']}; next: "
                     + (PHASEB_ORDER[PHASEB_ORDER.index(name) + 1] if name != PHASEB_ORDER[-1] else 'done'))
        commit(files, f'T-ACC Phase B checkpoint: {name} ({LABELS[name].split(" ")[0]})')
        push(a.branch)


# ------------------------------------------------------------------------------------------- results
def _rate(rows, value, count, n, ci):
    per = [dict(seed=r['seed'], value=r[value], count=r[count], n=r[n], cp95=r[ci]) for r in rows]
    return dict(per_seed=per, mean=sum(p['value'] for p in per) / len(per))


def _seeded(vals):
    m = sum(vals) / len(vals)
    sd = (sum((v - m) ** 2 for v in vals) / (len(vals) - 1)) ** .5 if len(vals) > 1 else None
    return dict(mean=m, std_ddof1=sd, per_seed=vals)


def category_entry(result, pixels):
    rows = sorted(result['rows'], key=lambda r: r['seed'])
    e = dict(n_good=rows[0]['n_good'], n_defect=rows[0]['n_defect'],
             image_auroc=_seeded([r['auroc'] for r in rows]),
             recall_at_threshold=_rate(rows, 'recall', 'caught', 'n_defect', 'recall_cp95'),
             fa=_rate(rows, 'false_alarm_rate', 'false_alarms', 'n_good', 'fa_cp95'),
             oracle_recall_at_5fa=dict(label='ORACLE (test-set-chosen threshold; not the deployment threshold)',
                                       per_seed=[r['oracle_recall_at_5fa'] for r in rows],
                                       mean=sum(r['oracle_recall_at_5fa'] for r in rows) / len(rows)),
             pixel_auroc=None, aupro=None,
             per_defect_type=rows[0].get('per_defect_type') or None,
             point_bar_pass={str(r['seed']): r['point_bar_pass'] for r in rows},
             thresholds=[r['threshold'] for r in rows])
    if pixels:
        pr = sorted(pixels['rows'], key=lambda r: r['seed'])
        if all(r.get('pixel_auroc') is not None for r in pr):
            e['pixel_auroc'] = _seeded([r['pixel_auroc'] for r in pr])
            e['aupro'] = _seeded([r['pixel_aupro'] for r in pr])
            e['pixel_scope'] = pixels.get('scope')
    return e


def write_results(out, digest, freeze_commit=None, now=None):
    from scipy.stats import beta

    def cp(x, n):
        lo = 0.0 if x == 0 else float(beta.ppf(.025, x, n - x + 1))
        hi = 1.0 if x == n else float(beta.ppf(.975, x + 1, n - x))
        return [lo, hi]
    cfg_path = EXP / 'CONFIG.json'
    datasets = {}
    for name in PHASEB_ORDER:
        base = Path(out) / digest / name
        cats = {}
        for d in sorted(base.glob('*')) if base.exists() else []:
            if (d / 'result.json').exists():
                result = json.loads((d / 'result.json').read_text())
                pix = json.loads((d / 'pixels.json').read_text()) if (d / 'pixels.json').exists() else None
                cats[d.name] = category_entry(result, pix)
        expected = {'visa': VISA_CATEGORIES, 'mvtec': MVTEC_CATEGORIES, 'ksdd2': ['ksdd2']}.get(name)
        missing = [c for c in expected if c not in cats] if expected else []
        status = 'NOT_RUN' if not cats else ('PARTIAL' if missing or name == 'mvtec_ad2' else 'COMPLETE')
        macro = dict(n_categories=len(cats), image_auroc_mean=None, image_auroc_per_seed=None,
                     pooled_recall_seed0=None, pooled_fa_seed0=None, pooled_claim_allowed=False)
        if cats:
            ns = len(next(iter(cats.values()))['image_auroc']['per_seed'])
            macro['image_auroc_per_seed'] = [sum(c['image_auroc']['per_seed'][j] for c in cats.values()) / len(cats)
                                             for j in range(ns)]
            macro['image_auroc_mean'] = sum(macro['image_auroc_per_seed']) / ns
            px = [c['pixel_auroc']['mean'] for c in cats.values() if c['pixel_auroc']]
            ap = [c['aupro']['mean'] for c in cats.values() if c['aupro']]
            macro['pixel_auroc_mean'] = sum(px) / len(px) if len(px) == len(cats) else None
            macro['aupro_mean'] = sum(ap) / len(ap) if len(ap) == len(cats) else None
            caught = sum(c['recall_at_threshold']['per_seed'][0]['count'] for c in cats.values())
            nd = sum(c['n_defect'] for c in cats.values())
            fa = sum(c['fa']['per_seed'][0]['count'] for c in cats.values())
            ng = sum(c['n_good'] for c in cats.values())
            macro['pooled_recall_seed0'] = dict(value=caught / nd, count=caught, n=nd, cp95=cp(caught, nd))
            macro['pooled_fa_seed0'] = dict(value=fa / ng, count=fa, n=ng, cp95=cp(fa, ng))
            macro['minimum_defect_count_met'] = nd >= 300
            macro['pooled_claim_allowed'] = False
            macro['claim_limit'] = 'Public benchmark results, not a partner-product validation; count alone does not establish the operational bar or independent sampling.'
        macro['scope'] = 'Only the explicitly counted completed categories; no full-dataset claim while status is PARTIAL.'
        datasets[name] = dict(label=LABELS[name], status=status, categories_missing=missing, categories=cats,
                              macro=macro)
    head = lambda: subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    if freeze_commit is None:
        freeze_commit = subprocess.run(['git', 'log', '-1', '--format=%H', '--', 'experiments/2026-12-28-accuracy/CONFIG.json'],
                                       cwd=ROOT, capture_output=True, text=True).stdout.strip()
    res = dict(version=json.loads(cfg_path.read_text()).get('version', 'v1') if cfg_path.exists() else 'v1',
               config_sha256=digest, freeze_commit=freeze_commit, code_commit=head(),
               run_all_sha256=sha256(__file__), generated_utc=now or time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
               headline_rule='Headline = recall/FA at the frozen normal-only 96th-percentile threshold; pass = '
                             'recall>=0.90 AND FA<=0.05 (point), CP95 bounds shown; pooled claim only if defects>=300',
               oracle_note='oracle_recall_at_5fa is ORACLE (threshold chosen on the test set) and is never the headline',
               datasets=datasets)
    validate(res, SCHEMA)
    (RES / 'phaseB_results.json').write_text(json.dumps(res, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    (RES / 'phaseB_schema.json').write_text(json.dumps(SCHEMA, indent=2) + '\n', encoding='utf-8')
    return res


def validate(obj, schema, root=None, path='$'):
    """Minimal validator for the subset of JSON Schema used in SCHEMA (required/type/enum/properties/$ref)."""
    root = root or schema
    if '$ref' in schema:
        schema = root['$defs'][schema['$ref'].split('/')[-1]]
    types = schema.get('type')
    tmap = dict(object=dict, array=list, string=str, integer=int, null=type(None), number=(int, float), boolean=bool)
    if types:
        ts = types if isinstance(types, list) else [types]
        if not any(isinstance(obj, tmap[t]) for t in ts):
            raise ValueError(f'{path}: expected {types}')
    if 'enum' in schema and obj not in schema['enum']:
        raise ValueError(f'{path}: {obj} not in {schema["enum"]}')
    if isinstance(obj, dict):
        for k in schema.get('required', []):
            if k not in obj:
                raise ValueError(f'{path}: missing {k}')
        for k, s in schema.get('properties', {}).items():
            if k in obj and obj[k] is not None:
                validate(obj[k], s, root, f'{path}.{k}')
        if isinstance(schema.get('additionalProperties'), dict):
            for k, v in obj.items():
                if k not in schema.get('properties', {}):
                    validate(v, schema['additionalProperties'], root, f'{path}.{k}')


# ------------------------------------------------------------------------------------------- main
def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('--visa-root', required=True, help='<VISA> extracted VisA (raw or 1cls layout)')
    p.add_argument('--mvtec-root', help='<MVTEC> MVTec AD root (category folders)')
    p.add_argument('--ksdd2-root', help='<KSDD2> root with train/ and test/ (*_GT.png masks)')
    p.add_argument('--ad2-root', help='<AD2> MVTec AD 2 root; scenes with test_public/ are scored (PARTIAL)')
    p.add_argument('--reference-cache', default=str(ROOT / 'artifacts' / 'phaseB-reference-cache'))
    p.add_argument('--phaseb-out', default=str(RES / 'phaseB'))
    p.add_argument('--branch', default='exp/2026-12-28-accuracy')
    p.add_argument('--a3-batch-size', type=int, default=8)
    p.add_argument('--skip-a3', action='store_true', help='freeze from completed rows only (logged)')
    p.add_argument('--dry-run', action='store_true', help='print the plan; no model, scoring, file write or git')
    p.add_argument('--resume', action='store_true', help='continue after an existing freeze/Phase B checkpoint')
    a = p.parse_args(argv)
    dry = a.dry_run
    if not dry:
        for env in ('VISUREX_DINOV2_SOURCE', 'TORCH_HOME'):
            if not os.environ.get(env):
                raise SystemExit(f'{env} must be set (freeze_candidate/frozen_eval verify weights and source)')
        if freeze_state() != 'absent' and not a.resume:
            raise SystemExit('Freeze exists; pass --resume to continue from saved state')
    log('PLAN', 'dry-run' if dry else 'execute', 'root', ROOT)
    if not a.skip_a3:
        step_a3(a, dry)
    else:
        log('A3 SKIPPED by flag; only completed 3-seed A3 rows can enter selection')
    state = step_select_and_freeze(a, dry)
    fc = step_commit_freeze(a, state, dry)
    if dry and state != 'committed':
        log('WOULD RUN Phase B after freeze commit:', PHASEB_ORDER)
        step_phaseb(a, 'DRYRUN', True)
        return
    digest = (EXP / 'CONFIG.sha256').read_text().split()[0]
    log('FREEZE', digest, 'commit', fc)
    step_phaseb(a, digest, dry)
    if not dry:
        write_results(Path(a.phaseb_out), digest)
        write_status(f'DONE Phase B; results/phaseB_results.json; freeze {fc}')
        commit([RES / 'phaseB_results.json', RES / 'STATUS'], 'T-ACC Phase B results summary')
        push(a.branch)
        done=git('rev-parse','HEAD').stdout.strip()
        subprocess.run(['gh','pr','comment','11','--body',f'[codex] T-ACC B DONE {done}\nVisA H,MVTec andKSDD2 saved;AD2 omitted;production HOLD.'],cwd=ROOT,check=True)


if __name__ == '__main__':
    main()
