"""Read-only reviewer pages and explicit entry into the seeded demo."""
import json
from pathlib import Path
from urllib.parse import quote, urlencode
from fastapi import APIRouter, Query, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse, Response
from .. import reviewer as reviewer_data
from ..reviewer import load_results
from ..reviewer import demo_pack
from ..reviewer.demo_pack import load_pack
from ..reviewer.testset import PAGE_SIZE, load_testset
from ..reviewer import sampling
from datetime import datetime, timezone
from ..exports import csv_table
import hashlib
import os
import random
import re

CHECKS = Path(__file__).resolve().parents[1] / "reviewer/checks.json"
PAPER_URL = "https://openaccess.thecvf.com/content_CVPR_2019/html/Bergmann_MVTec_AD_--_A_Comprehensive_Real-World_Dataset_for_Unsupervised_Anomaly_Detection_CVPR_2019_paper.html"
ROUTES = [("/", "Overview"), ("/results", "Results & method"),
          ("/try", "Try it"), ("/evidence", "Evidence")]

# Try it: one guided flow, five steps, each a plain server URL (/try?step=N).
TRY_STEPS = [(1, "Register part"), (2, "Good pieces"), (3, "Defect examples"), (4, "Earn trust"), (5, "Inspector check")]
CHOICES = {"accept": "Accept", "retake": "Retake", "reject": "Reject"}
# One trust ladder, same names, order and words on every page (Overview, Try it step 4, Evidence).
LADDER_NOTES = [
    ("Manual", "The inspector checks every piece. VisureX only records."),
    ("Collecting", "VisureX gathers good pieces to compare against."),
    ("Shadowing", "VisureX scores each piece in silence. Its calls are compared with the inspector’s, never shown."),
    ("Assisting", "VisureX shows “Look here” to the inspector, who still decides."),
]
LADDER = [name for name, _ in LADDER_NOTES]
EXPLORE = {"screw": "MVTec screw", "ksdd2": "KolektorSDD2"}
# One checks vocabulary for the screw: Try it step 1 registers these checks and Evidence lists their status.
# They are the MVTec AD screw defect types, named as in the dataset (test/<type>/).
SCREW_CHECKS = [("thread_side", "Thread side"), ("thread_top", "Thread top"), ("scratch_head", "Scratch head"),
                ("scratch_neck", "Scratch neck"), ("manipulated_front", "Manipulated front")]
TYPE_NAMES = dict(SCREW_CHECKS)
# Blind check decisions in the query string: one letter per piece (p1..pN), "-" for not decided yet.
DECISION_CODES = {"accept": "a", "retake": "t", "reject": "r"}
CODE_CHOICES = {v: k for k, v in DECISION_CODES.items()}
# Served kinds: the 768 px default, 160 px thumbnails (picker) and 1024 px copies (viewer srcset).
IMAGE_KINDS = {"image": "image", "heat": "heatmap", "full": "image_full", "thumb": "image_sm",
               "image1024": "image_lg", "heat1024": "heat_lg"}


REPOSITORY_URL = "https://github.com/basavarajnaduvinamani/vizurex-edge-ai"
# Absolute base for og:url and og:image (social previews need absolute URLs).
SITE_URL = os.environ.get("VISUREX_SITE_URL", "https://visurex-demo.vercel.app").rstrip("/")
STATIC = Path(__file__).resolve().parents[1] / "static"
EXTERNAL_LINK = re.compile(r'<a (?![^>]*\brel=)([^>]*\bhref="https?://)')


def asset_version():
    """Short content hash of the stylesheet, scripts and icons: the ?v= query that lets /static be cached
    as immutable (vercel.json) while a changed file still reaches every browser at once."""
    digest = hashlib.sha256()
    files = [STATIC / "reviewer.css", STATIC / "htmx.min.js", *sorted((STATIC / "reviewer").glob("*.mjs")),
             *sorted((STATIC / "icons").glob("*")), STATIC / "og.png"]
    for path in files:
        if path.is_file():
            digest.update(path.name.encode() + path.read_bytes())
    return digest.hexdigest()[:10]


def mark_external(html):
    """Every link that leaves the site gets rel="noopener" and the class the CSS uses for its \u2197 mark."""
    return EXTERNAL_LINK.sub(r'<a rel="noopener" data-ext \1', html)


def page_meta(page, values, n=None):
    """Meta description per page (also og:description); numbers come from results.json."""
    caught, good = values["evidence.assist_defective"]["display"], values["evidence.assist_good"]["display"]
    v2 = "acc2.mvtec_ad.macro_auroc" in values
    mvtec = values["acc2.mvtec_ad.macro_auroc" if v2 else "mvtec.macro_auroc_k8"]["display"]
    ncat = values["acc2.mvtec_ad.n_categories" if v2 else "mvtec.n_categories"]["display"]
    text = {
        "landing": "VisureX photographs small metal parts from four sides, compares every view with known-good "
                   "parts and shows the inspector where to look. The inspector decides.",
        "results": f"Public benchmark results for VisureX: image AUROC {mvtec} "
                   f"on MVTec AD, all {ncat} categories, a pre-registered screw run published as a miss, and every miss shown. "
                   "Each number links to its source.",
        "evidence": f"What a VisureX check must pass before it assists an inspector: {caught} of {caught} defects "
                    f"caught and 0 of {good} good parts flagged on a held-out test. Every real part is Manual today.",
        "sampling": "Plan a lot sample with the public-domain MIL-STD-105E tables (single sampling, normal "
                    "inspection, level II) and see how imperfect inspection bends the OC curve. VisureX changes "
                    "who looks at a sampled piece, never n or Ac.",
        "model": "Model card of the VisureX Try-it model: backbone, input, references, threshold, results with "
                 "intervals per dataset, latency and known limits, every number from results.json.",
        "record": "A demo inspection record from Try it: each piece, the inspector's call, VisureX's call and "
                  "whether they agree. Demo record, not a plant result.",
        "sources": "Every number on the VisureX reviewer preview with its source file, rule or formula, and the "
                   "commit it was read at.",
    }
    tasks = {
        1: "Register a part the way a QC bench owner would: name, views per piece and the checks to run.",
        2: f"The {values['calib.references']['display']} known-good screws the VisureX model compares every "
           "piece against, picked at random, not by score.",
        3: "The defective screws used to test VisureX, never to train it. First file of each MVTec defect folder.",
        4: "The evidence this sample check must earn before it assists: the trust ladder from Manual to Assisting, "
           "and the counts it still misses.",
        5: "Check real MVTec screw pieces like an inspector: VisureX says Looks normal or Look here, the label "
           "stays hidden until you decide.",
    }
    if page == "tryit":
        return tasks.get(n, tasks[1])
    return text.get(page.split()[-1].replace("pg-", ""), text["landing"])


def source_url(values, key):
    """Where a number comes from: its file at the recorded commit, or its row on /sources for a rule or formula."""
    row = values[key]
    if row["source"].startswith(("rule:", "computed:")):
        return "/sources#k-" + key
    return REPOSITORY_URL + "/blob/" + row["source_commit"] + "/" + row["source"]


GENERATOR = "app/scripts/build_results_json.py"


def generator_commit(values):
    """The commit the generator recorded as its own code provenance (the last commit that touched it).
    A rule or formula row's own commit can predate the generator file, so its link would 404."""
    row = values.get("fa.0_of_41_upper95")
    return row["source_commit"] if row else "main"


def source_rows(values):
    """Every results.json key for the /sources page: grouped by its first part, in key order."""
    groups = {}
    gen = generator_commit(values)
    for key in sorted(values):
        row = values[key]
        kind = "file" if not row["source"].startswith(("rule:", "computed:")) else row["source"].split(":", 1)[0]
        text = row["source"].split(":", 1)[1] if kind != "file" else row["source"]
        groups.setdefault(key.split(".", 1)[0], []).append(dict(
            key=key, kind=kind, text=text, label=row.get("label", ""), commit=row["source_commit"],
            link=(REPOSITORY_URL + "/blob/" + row["source_commit"] + "/" + row["source"]) if kind == "file"
            else (REPOSITORY_URL + "/blob/" + gen + "/" + GENERATOR)))
    order = ["acc2", "tested", "mvtec", "screw", "prereg", "probe", "evidence", "fa", "ksdd2", "visa", "compute", "explore", "breakdown", "latency",
             "model", "card", "tools", "tryit", "samples", "calib", "try", "live", "bottle", "kdemo", "text"]
    return dict(sorted(groups.items(), key=lambda g: (order.index(g[0]) if g[0] in order else len(order), g[0])))


def live_run(values):
    """The in-browser run, only when the model pack is on disk, parity.json passed on every sample and the
    browser run (browser_parity.json, scripts/live_parity.mjs) matched every recorded score within the bar."""
    if values.get("live.parity_ok", {}).get("value") != "true" or "live.download_mb" not in values:
        return None
    # T-B16: the exported model passing on CPU is not enough; the browser run must match on the served images.
    if values.get("live.browser_parity_ok", {}).get("value") != "true":
        return None
    if not (demo_pack.PACK_DIR / "model" / "bank.json").is_file():
        return None
    return dict(model=demo_pack.URL + "model/", parity=parity_scores(),
                bytes=values["live.model_bytes"]["value"] + values["live.runtime_bytes"]["value"])


def parity_scores():
    """Recorded score per parity image (parity.json rows), the reference a live run on that image is held to.
    Only these images get a recorded comparison; an upload or any other image gets none."""
    path = demo_pack.PACK_DIR / "model" / "parity.json"
    try:
        rows = json.loads(path.read_text(encoding="utf-8")).get("rows", [])
    except (OSError, ValueError):
        return {}
    return {r["sample"]: float(r.get("recorded_score", r.get("recorded")))
            for r in rows if "sample" in r and r.get("recorded_score", r.get("recorded")) is not None}


# Accuracy v2 datasets in display order, and the earlier number each one is compared with (none for MVTec AD 2).
ACC2_ORDER = ("visa_report", "mvtec_ad", "ksdd2", "mvtec_ad2_partial")
ACC2_OLD = {"visa_report": "visa.macro_auroc_k16", "mvtec_ad": "mvtec.macro_auroc_k8", "ksdd2": "ksdd2.full.auroc"}


def acc2_rows(values):
    """[(dataset, earlier macro key or None, [category, ...])] from results.json; empty when v2 is not merged."""
    if "acc2.status" not in values:
        return []
    rows = []
    for d in ACC2_ORDER:
        if f"acc2.{d}.label" not in values:
            continue
        cats = sorted(k.split(".")[3] for k in values if k.startswith(f"acc2.{d}.cat.") and k.endswith(".image_auroc"))
        old = ACC2_OLD.get(d)
        rows.append((d, old if old in values else None, cats))
    return rows


def defect_rows(values):
    """MVTec AD defect types as "defects.type.<cat>.<type>." prefixes, highest recall first (ties by name)."""
    keys = [k[:-len("recall")] for k in values if k.startswith("defects.type.") and k.endswith(".recall")]
    return sorted(keys, key=lambda k: (-values[k + "recall"]["value"], k))


def latency_rows(values):
    """Latency rows present in results.json (latency.<slug>.p50_ms), in generator order."""
    rows = [k.split(".")[1] for k in values if k.startswith("latency.") and k.endswith(".p50_ms")]
    return sorted(rows, key=lambda r: (not r.startswith("gpu"), r))


def trust_status(values):
    """Where the recorded sample check stands on the trust ladder, from results.json counts.

    A replay of a recorded run is never Assisting: the highest it can show is Shadowing.
    """
    caught, defects = values["samples.caught"]["value"], values["samples.defects"]["value"]
    false_alarms, good = values["samples.false_alarms"]["value"], values["samples.good"]["value"]
    need_defects, need_good = values["evidence.assist_defective"]["value"], values["evidence.assist_good"]["value"]
    defects_met = defects >= need_defects and caught == defects
    good_met = good >= need_good and false_alarms == 0
    met = defects_met and good_met
    # A real error (a missed defect, a flagged good piece) is a miss; too few pieces seen so far is only "on track".
    defects_err, good_err = caught < defects, false_alarms > 0
    return dict(rung="Shadowing", met=met, defects_met=defects_met, good_met=good_met,
                defects_err=defects_err, good_err=good_err, ladder=LADDER,
                label="Shadowing — collecting evidence before it assists" if not met else "Shadowing — replay only, not a live run")


# ---- T-B16 tools ----------------------------------------------------------------------------
# VisureX's sourced bounds the tools start from: one-sided 95% lower bound on the catch rate and upper
# bound on the false-alarm rate (Clopper-Pearson), per dataset.
# Model v2 (the frozen model behind the headline numbers) first; the earlier run only when v2 keys are absent.
BOUNDS = {
    "ksdd2": (("KolektorSDD2, Model v2 (development)", "acc2.ksdd2.recall_lb95", "acc2.ksdd2.fa_ub95"),
              ("KolektorSDD2, earlier baseline", "ksdd2.full.recall_lb95", "ksdd2.full.fa_ub95")),
    "screw": (("MVTec screw, Model v2 (development)", "acc2.mvtec_ad.cat.screw.recall_lb95",
               "acc2.mvtec_ad.cat.screw.fa_ub95"),
              ("MVTec screw, Try-it model (exploratory)", "explore.screw.recall_lb95", "explore.screw.fa_ub95")),
}
TOOL_PAGES = {"sampling", "model"}


def bounds_options(values):
    out = []
    for k, choices in BOUNDS.items():
        for name, rk, fk in choices:
            if rk in values and fk in values:
                out.append(dict(key=k, name=name, r=values[rk]["value"], f=values[fk]["value"], rk=rk, fk=fk))
                break
    return out


def percent_arg(text, default, lo, hi):
    """A percent from the query string (e.g. "1.5"), clamped; the default (a fraction) when unreadable."""
    try:
        value = float(text) / 100
    except (TypeError, ValueError):
        return default
    return default if value != value else min(hi, max(lo, value))


def ladder_state(values, p, r, f):
    options = bounds_options(values)
    start = options[0] if options else dict(r=0.9, f=0.05)
    pv = percent_arg(p, values["tools.example_p"]["value"], 0.001, 0.5)
    rv = percent_arg(r, start["r"], 0, 1)
    fv = percent_arg(f, start["f"], 0, 0.5)
    defects, good = values["evidence.assist_defective"]["value"], values["evidence.assist_good"]["value"]
    out = sampling.trust_ladder(pv, rv, fv, defects, good)
    show = dict(pieces=sampling.count(out["pieces"]), good_seen=sampling.count(out["good_seen"]),
                pass_defects=sampling.pct(out["pass_defects"]), pass_good=sampling.pct(out["pass_good"]),
                joint=sampling.pct(out["joint"]), attempts=sampling.times(out["attempts"]))
    fmt = lambda v: f"{v * 100:.1f}".rstrip("0").rstrip(".")
    presets = [dict(name=o["name"], rk=o["rk"], fk=o["fk"], href="/evidence?" + urlencode(
        dict(p=fmt(pv), r=fmt(o["r"]), f=fmt(o["f"]))) + "#sim") for o in options]
    # A check exactly at the bar's own bounds (the best the 29 / 59 counts can prove).
    lb, ub = values["evidence.assist_recall_lb95"]["value"], values["evidence.assist_fa_ub95"]["value"]
    presets.append(dict(name="A check at the bar’s own bounds", rk="evidence.assist_recall_lb95",
                        fk="evidence.assist_fa_ub95",
                        href="/evidence?" + urlencode(dict(p=fmt(pv), r=fmt(lb), f=fmt(ub))) + "#sim"))
    measured = [(o["r"], o["f"]) for o in options]
    return dict(p=fmt(pv), r=fmt(rv), f=fmt(fv), out=show, defects=defects, good=good, presets=presets,
                takeaway=ladder_takeaway(out["joint"], rv, fv, measured),
                measured=";".join(f"{a:.6f},{b:.6f}" for a, b in measured))


def ladder_takeaway(joint, r, f, measured):
    """T-B18: one line under the pass chance, only when it is below 1% (static/reviewer/tools.mjs says the same).
    "Today's measured bounds" only when r and f are one of VisureX's sourced bounds (to 0.05 points)."""
    if not joint < 0.01:
        return ""
    near = any(abs(r - a) < 0.0006 and abs(f - b) < 0.0006 for a, b in measured)
    lead = "At today’s measured bounds" if near else "At these rates"
    return f"{lead}, a check would not reach Assisting yet; it first needs a higher catch rate or fewer false alarms. The bar is strict on purpose."


def sampling_state(values, lot, aql, bounds):
    try:
        lot_n = int(float(lot)) if lot else values["tools.example_lot"]["value"]
    except ValueError:
        lot_n = values["tools.example_lot"]["value"]
    lot_n = min(10_000_000, max(2, lot_n))
    try:
        aql_s = sampling.normal_aql(aql) if aql else sampling.normal_aql(values["tools.example_aql"]["value"])
    except ValueError:
        aql_s = sampling.normal_aql(values["tools.example_aql"]["value"])
    options = bounds_options(values)
    chosen = next((o for o in options if o["key"] == bounds), options[0])
    plan = sampling.lot_plan(lot_n, aql_s)
    a = float(aql_s) / 100
    r, f = chosen["r"], chosen["f"]
    pa = lambda q: sampling.accept_probability(q, plan["n"], plan["ac"])
    # Three readings of the same plan (T-B18): perfect inspection; every VisureX flag counted as a reject
    # (no inspector review); VisureX flags and the inspector reviews each flag (false alarms cleared,
    # misses escape unseen).
    shown = dict(good_lot=sampling.pct(pa(sampling.observed_rate(0, r, f))),
                 good_lot_review=sampling.pct(pa(sampling.observed_rate_reviewed(0, r))),
                 aql_perfect=sampling.pct(pa(a)), aql_seen=sampling.pct(pa(sampling.observed_rate(a, r, f))),
                 aql_review=sampling.pct(pa(sampling.observed_rate_reviewed(a, r))))
    oc = sampling.oc_svg(plan["n"], plan["ac"], r, f)
    oc_sm = sampling.oc_svg(plan["n"], plan["ac"], r, f, sampling.OC_BOX_SM)
    rows = [dict(p=sampling.pct(p), perfect=sampling.pct(x), seen=sampling.pct(y), review=sampling.pct(z))
            for (p, x), (_, y), (_, z) in list(zip(oc["points"], oc["seen_points"], oc["review_points"]))[::6]]
    return dict(lot=lot_n, aql=aql_s, aqls=sampling.AQLS, plan=plan, options=options, chosen=chosen, shown=shown,
                oc=oc, oc_sm=oc_sm, oc_rows=rows, box=sampling.OC_BOX, table=sampling.TABLE_II_A,
                letters=sampling.LETTERS,
                table_i=sampling.TABLE_I, table_json=json.dumps(sampling.table_json(), separators=(",", ":")))


def record_rows(pack, rows, kp, values, stamp):
    """Try it, end of the inspector check: one record row per piece (B3)."""
    sha = values.get(kp + "model.pack_sha8", {}).get("display", "")
    out = []
    for r in rows:
        sample = r["s"]
        call = CHOICES.get(r["choice"], "")
        vx = "Look here" if sample["flagged"] else "Looks normal"
        if r["code"] == "t":
            agree = "No call (retake)"
        else:
            agree = "Agree" if (r["code"] == "r") == bool(sample["flagged"]) else "Disagree"
        out.append(dict(piece=r["piece"], inspector=call, visurex=vx, agreement=agree, sha=sha,
                        threshold=f"{float(sample['threshold']):.4f}", key=kp + "tryit." + sample["id"], stamp=stamp))
    return out


RECORD_COLUMNS = ("Piece", "Inspector call", "VisureX call", "Agreement", "Model sha8", "Threshold", "Recorded (UTC)")


def build_router(ident, env):
    router = APIRouter()
    # Every template (also the htmx partial) can link a number to its source.
    env.globals["source_url"] = lambda key: source_url(load_results(), key)
    env.globals["ladder_notes"] = dict(LADDER_NOTES)
    env.globals["ladder"] = LADDER

    env.globals["asset_v"] = asset_version()
    env.globals["site_url"] = SITE_URL

    def render(step, title, template="reviewer/stub.html", page="stub", path="/", **extra):
        extra.setdefault("pack", load_pack())
        values = load_results()
        extra.setdefault("description", page_meta(page, values, extra.get("n")))
        extra.setdefault("acc2", acc2_rows(values))
        return HTMLResponse(mark_external(env.get_template(template).render(
            step=step, title=title, page=page, routes=ROUTES, results=values, paper_url=PAPER_URL, **extra,
            canonical=SITE_URL + path, repository_url=REPOSITORY_URL,
            evidence_url=lambda key: source_url(values, key))))

    @router.get("/")
    def landing():
        return render(1, "Overview", "reviewer/landing.html", "landing",
                      doc_title="VisureX: visual inspection for small metal parts")

    @router.get("/results")
    def results():
        values = load_results()
        # Hardest of 15: every MVTec category, lowest AUROC first.
        cats = sorted((k for k in values if k.startswith("mvtec.cat.")), key=lambda k: (values[k]["value"], k))
        ksdd2 = [c for c in ("k8", "k16", "k64", "full") if f"ksdd2.{c}.auroc" in values]
        # T-B17 VisA smoke run: per-category k=16 AUROC, lowest first; empty when its results are not merged.
        visa = sorted((k for k in values if k.startswith("visa.cat.") and k.endswith(".auroc")),
                      key=lambda k: (values[k]["value"], k)) if "visa.macro_auroc_k16" in values else []
        # Threshold explorer: only datasets whose per-image scores are merged (results.json and explorer.json).
        explorer = reviewer_data.load_explorer() or {}
        explore = [d for d in EXPLORE if f"explore.{d}.threshold" in values and d in explorer]
        types = sorted({k.split(".")[2] for k in values if k.startswith("breakdown.") and k.endswith(".recall")})
        pack = load_pack()
        misses = [s for s in pack.samples if not s["good"] and not s["flagged"]] if pack.state == "ok" else []
        latency = latency_rows(values)
        # MVTec AD recall per defect type (T-EXTRA B): best first; the hardest six are shown open.
        dtypes = defect_rows(values)
        fewshot = [d for d in ACC2_ORDER if any(f"fewshot.{d}.k{k}" in values for k in (1, 4, 8))]
        fewshot_cats = {d: sorted(k[len(f"fewshot.{d}.cat."):-len(".k16")] for k in values
                                  if k.startswith(f"fewshot.{d}.cat.") and k.endswith(".k16")) for d in fewshot}
        return render(2, "Results & method", "reviewer/results.html", "results", path="/results", cats=cats, ksdd2=ksdd2, visa=visa,
                      explore=explore, explore_names=EXPLORE, types=types, type_names=TYPE_NAMES, misses=misses,
                      latency=latency, pack=pack, acc2=acc2_rows(values), dtypes=dtypes, fewshot=fewshot, fewshot_cats=fewshot_cats)

    @router.get("/results/explorer.json")
    def explorer_data():
        data = reviewer_data.load_explorer()
        if not data:
            return Response(status_code=404)
        return JSONResponse(data, headers={"Cache-Control": "public, max-age=300"})

    def demo_parts(values):
        """Extra Try-it packs (bottle, KolektorSDD2), each only when its files and results.json keys are both present."""
        extra = {}
        for part in ("bottle", "ksdd2"):
            lo, hi = demo_pack.PARTS[part]["axis"]
            if lo in values and hi in values:
                pack = load_pack(part=part, axis=(values[lo]["value"], values[hi]["value"]))
                if pack.state != "pending":
                    extra[part] = pack
        return extra

    @router.get("/sample-check")
    def sample_check(sample: str = "", part: str = "", engine: str = ""):
        if engine:
            # The old browser-scoring page stays reachable for its own tests; Try it never links to it.
            return RedirectResponse("/sample-check/classic?engine=" + quote(engine), 307)
        query = [("step", "5")] if sample or part else []
        query += [(k, v) for k, v in (("part", part),) if v]
        piece = piece_for(part or "screw", sample) if sample else None
        if piece:
            query.append(("piece", piece))
        return RedirectResponse("/try" + ("?" + urlencode(query) if query else ""), 307)

    def part_pack(part, values=None):
        if part == "screw":
            return load_pack()
        return demo_parts(values or load_results()).get(part)

    def piece_for(part, sample_id):
        pack = part_pack(part)
        return pack.piece_of(sample_id) if pack and pack.state == "ok" else None

    # Old links named the sample (and so the defect); they now land on its opaque piece id.
    env.globals["piece_for"] = lambda sample_id, part="screw": piece_for(part, sample_id) or "p1"

    @router.get("/try/img/{piece}/{kind}")
    def try_image(piece: str, kind: str, part: str = "screw"):
        """Step-5 images under opaque names: the URL says which piece, never which defect."""
        pack = part_pack(part) if part in demo_pack.PARTS else None
        sample = pack.piece(piece) if pack and pack.state == "ok" else None
        if not sample or kind not in IMAGE_KINDS or not sample.get(IMAGE_KINDS[kind]):
            return Response(status_code=404)
        name = sample[IMAGE_KINDS[kind]].rsplit("/", 1)[-1]
        path = demo_pack.part_dir(part) / name
        if not path.is_file():
            # Lossless live inputs live in the explicitly supported png/ subfolder.
            path = demo_pack.part_dir(part) / "png" / name
        if not path.is_file():
            return Response(status_code=404)
        media = {".webp": "image/webp", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
        return FileResponse(path, media_type=media.get(path.suffix.lower(), "application/octet-stream"),
                            headers={"Cache-Control": "public, max-age=86400"})

    def blind_state(pack, piece, d, choice, reveal, view):
        """Step 5: the selected piece, every decision so far (query string d, one letter per piece) and,
        once all pieces are decided, the tally."""
        pieces = pack.pieces
        ids = [p for p, _ in pieces]
        pid = piece if piece in ids else ids[0]
        index = ids.index(pid)
        codes = list(d) if len(d) == len(ids) and all(c in "atr-" for c in d) else ["-"] * len(ids)
        if choice in DECISION_CODES:
            codes[index] = DECISION_CODES[choice]
        state = "".join(codes)
        mode = "img" if view == "img" else "heat"

        def link(**change):
            q = dict(step="5", piece=pid, part=pack.part, view=mode, d=state)
            q.update(change)
            pairs = [("step", "5"), ("piece", q["piece"])]
            pairs += [("part", q["part"])] if q["part"] != "screw" else []
            pairs += [("view", "img")] if q["view"] == "img" else []
            pairs += [("d", q["d"])] if q["d"].strip("-") else []
            pairs += [("reveal", "1")] if q.get("reveal") else []
            return "/try?" + urlencode(pairs)

        def decide(key):
            new = list(codes)
            new[index] = DECISION_CODES[key]
            return link(d="".join(new))

        def right(sample, code):
            return (code == "r" and not sample["good"]) or (code == "a" and sample["good"])

        rows = []
        for (p, sample), code in zip(pieces, codes):
            rows.append(dict(piece=p, s=sample, code=code, choice=CODE_CHOICES.get(code, ""),
                             right=right(sample, code), vx_right=sample["flagged"] != sample["good"]))
        done = all(c != "-" for c in codes)
        nxt = next((r["piece"] for r in rows[index + 1:] + rows[:index] if r["code"] == "-"), None)
        tally = dict(you=sum(r["right"] for r in rows), vx=sum(r["vx_right"] for r in rows), n=len(rows),
                     retakes=codes.count("t")) if done else None
        own = CODE_CHOICES.get(codes[index], "")
        return dict(pid=pid, sel=pieces[index][1], idx=index + 1, rows=rows, decided=state, link=link,
                    decide=decide, choice=own, revealed=bool(own) or reveal == "1", tally=tally, next_piece=nxt,
                    any_decided=any(c != "-" for c in codes), mode=mode,
                    img=lambda p, kind: "/try/img/" + p + "/" + kind + ("?part=" + pack.part if pack.part != "screw" else ""))

    @router.get("/try/test/{part}/{tid}/{kind}")
    def test_image(part: str, tid: str, kind: str):
        """"Pick any test image": files under the opaque test id, never under their dataset name."""
        ts = load_testset(part) if part in ("screw", "ksdd2") else None
        item = ts.get(tid) if ts else None
        if not item or kind not in ("image", "heat", "full", "thumb"):
            return Response(status_code=404)
        if kind == "thumb":
            # 160 px copy from scripts/build_thumbs.py when present, else the image itself.
            name = item["files"]["image"]
            small = ts.folder / (str(Path(name).with_suffix("")) + "_160.webp")
            path = small if small.is_file() else ts.folder / name
        else:
            path = ts.folder / item["files"][kind]
        media = {".webp": "image/webp", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
        return FileResponse(path, media_type=media.get(path.suffix.lower(), "application/octet-stream"),
                            headers={"Cache-Control": "public, max-age=86400"})

    def test_state(ts, t, pg, td, view):
        """Step 5, "Pick any test image": a paged grid of every test image under opaque ids, the selected
        image, decisions so far (query string td: three digits of the id and one letter, per decided image)
        and the running tally over the decided images. Labels show only after a decision."""
        # Grid order: a fixed seeded shuffle, so neither position nor paging follows the export order.
        items = list(ts.items)
        random.Random("visurex-testset-v1:" + ts.part).shuffle(items)
        width = max(3, len(str(max(i["num"] for i in items))))
        ids = {i["id"] for i in items}
        codes = {}
        for num, code in re.findall(r"(\d{%d})([atr])" % width, td):
            tid = "t" + num
            if tid in ids:
                codes[tid] = code
        pages = -(-len(items) // PAGE_SIZE)
        sel = ts.get(t) or None
        page_n = int(pg) if pg.isdigit() and 1 <= int(pg) <= pages else None
        if page_n is None:
            page_n = (items.index(sel) // PAGE_SIZE + 1) if sel else 1
        shown = items[(page_n - 1) * PAGE_SIZE: page_n * PAGE_SIZE]
        sel = sel or shown[0]
        mode = "img" if view == "img" else "heat"
        state = "".join(f"{tid[1:].zfill(width)}{codes[tid]}" for tid in sorted(codes, key=lambda x: int(x[1:])))

        def link(**change):
            q = dict(t=sel["id"], pg=page_n, view=mode, td=state)
            q.update(change)
            pairs = [("step", "5"), ("set", "test")] + ([("part", ts.part)] if ts.part != "screw" else [])
            pairs += [("pg", str(q["pg"])), ("t", q["t"])]
            pairs += [("view", "img")] if q["view"] == "img" else []
            pairs += [("td", q["td"])] if q["td"] else []
            return "/try?" + urlencode(pairs)

        def decide(key):
            new = dict(codes)
            new[sel["id"]] = DECISION_CODES[key]
            enc = "".join(f"{tid[1:].zfill(width)}{new[tid]}" for tid in sorted(new, key=lambda x: int(x[1:])))
            return link(td=enc)

        def right(item, code):
            return (code == "r" and not item["good"]) or (code == "a" and item["good"])

        decided = [i for i in items if i["id"] in codes]
        tally = dict(n=len(decided), you=sum(right(i, codes[i["id"]]) for i in decided),
                     vx=sum(i["flagged"] != i["good"] for i in decided), retakes=sum(codes[i["id"]] == "t" for i in decided))
        index = items.index(sel)
        nxt = next((i for i in items[index + 1:] + items[:index] if i["id"] not in codes), None)
        own = CODE_CHOICES.get(codes.get(sel["id"], ""), "")
        cells = [dict(item=i, code=codes.get(i["id"], ""), right=right(i, codes.get(i["id"], ""))) for i in shown]
        return dict(ts=ts, ts_sel=sel, ts_cells=cells, ts_page=page_n, ts_pages=pages, ts_link=link, ts_decide=decide,
                    ts_choice=own, ts_tally=tally, ts_next=nxt, ts_mode=mode, ts_total=len(items),
                    ts_img=lambda tid, kind: "/try/test/" + ts.part + "/" + tid + "/" + kind)

    @router.get("/try")
    def try_it(request: Request, step: str = "1", sample: str = "", piece: str = "", view: str = "heat",
               part: str = "screw", choice: str = "", reveal: str = "", d: str = "",
               which: str = Query("", alias="set"), t: str = "", pg: str = "", td: str = ""):
        values = load_results()
        n = int(step) if step.isdigit() and 1 <= int(step) <= len(TRY_STEPS) else 1
        others = demo_parts(values)
        screw = load_pack()
        pack = others[part] if n == 5 and part in others else screw
        if sample and pack.state == "ok":
            # Old ?sample= links: same page under the opaque piece id.
            query = [(k, v) for k, v in request.query_params.multi_items() if k != "sample"]
            query.append(("piece", pack.piece_of(sample) or "p1"))
            return RedirectResponse("/try?" + urlencode(query), 307)
        parts = [("screw", demo_pack.PARTS["screw"])] + [(k, demo_pack.PARTS[k]) for k in others]
        ref_names, ref_images = demo_pack.load_refs()
        extra = dict(
            n=n, steps=TRY_STEPS, pack=pack, screw=screw, sel=None, mode="img" if view == "img" else "heat",
            parts=parts, kp=pack.info["prefix"], choice="", choices=CHOICES, revealed=False,
            checks=SCREW_CHECKS,
            ref_names=ref_names, ref_images=ref_images, ref_thumbs=demo_pack.ref_thumbs(ref_images), trust=trust_status(values), live=live_run(values))
        testset = load_testset(pack.part) if n == 5 and pack.part in ("screw", "ksdd2") else None
        extra["testset"] = testset
        if testset and which == "test":
            extra.update(test_state(testset, t, pg, td, view))
        if pack.state == "ok" and pack.samples:
            # The ground-truth label stays hidden until the inspector decides (or a link asks to show it).
            extra.update(blind_state(pack, piece, d, choice, reveal, view))
        # Page title per task, also set by the htmx swap (data-title on #flow, read by try.mjs).
        extra["page_title"] = f"{TRY_STEPS[n - 1][1]} · Try it"
        if request.headers.get("HX-Request") == "true":
            # htmx swap: only the flow block (hx-select picks #flow from it).
            return HTMLResponse(mark_external(env.get_template("reviewer/_try_flow.html").render(
                results=values, routes=ROUTES, **extra)))
        return render(3, extra["page_title"], "reviewer/try.html", "tryit", path=f"/try?step={n}", **extra)

    @router.get("/evidence")
    def evidence(p: str = "", r: str = "", f: str = ""):
        checks = json.loads(CHECKS.read_text(encoding="utf-8"))
        checks["checks"] = [dict(key=key, name=name, status="Manual", test="Scheduled", caught="—", good_flagged="—")
                            for key, name in SCREW_CHECKS]
        return render(4, "Evidence", "reviewer/evidence.html", "evidence", path="/evidence", checks=checks,
                      sim=ladder_state(load_results(), p, r, f))

    @router.get("/sampling")
    def sampling_page(lot: str = "", aql: str = "", bounds: str = ""):
        return render(0, "Lot-sampling planner", "reviewer/sampling.html", "results pg-sampling", path="/sampling",
                      tool="sampling", s=sampling_state(load_results(), lot, aql, bounds))

    @router.get("/model")
    def model_card():
        values = load_results()
        return render(0, "Model card", "reviewer/model.html", "results pg-model", path="/model", tool="model",
                      latency=latency_rows(values), live=live_run(values), acc2=acc2_rows(values))

    def record_state(part, d):
        values = load_results()
        others = demo_parts(values)
        pack = others[part] if part in others else load_pack()
        if pack.state != "ok" or not pack.samples:
            return None
        state = blind_state(pack, "p1", d, "", "", "heat")
        if not state["tally"]:
            return None
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        return pack, values, record_rows(pack, state["rows"], pack.info["prefix"], values, stamp), stamp, state

    @router.get("/try/record.csv")
    def record_csv(part: str = "screw", d: str = ""):
        found = record_state(part, d)
        if not found:
            return Response("Decide every piece first.", status_code=404, media_type="text/plain")
        pack, values, rows, stamp, _ = found
        head = [("Demo record, not a plant result",), (f"VisureX Try it · {pack.info['dataset']} {pack.info['noun']}",)]
        body = csv_table(RECORD_COLUMNS, [(r["piece"], r["inspector"], r["visurex"], r["agreement"], r["sha"],
                                           r["threshold"], r["stamp"]) for r in rows], preamble=head)
        name = f"visurex-demo-record-{pack.part}-{stamp[:10]}.csv"
        return Response(body, media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "no-store"})

    @router.get("/try/record")
    def record_page(part: str = "screw", d: str = ""):
        found = record_state(part, d)
        if not found:
            return RedirectResponse("/try?step=5" + (f"&part={quote(part)}" if part != "screw" else ""), 303)
        pack, values, rows, stamp, state = found
        q = urlencode([("part", pack.part), ("d", d)]) if pack.part != "screw" else urlencode([("d", d)])
        return render(0, "Inspection record", "reviewer/record.html", "results pg-record", path="/try/record",
                      tool="record", rec=rows, stamp=stamp, rpack=pack, tally=state["tally"], q=q,
                      kp=pack.info["prefix"])

    @router.get("/sources")
    def sources():
        values = load_results()
        return render(0, "Sources", "reviewer/sources.html", "evidence pg-sources", path="/sources",
                      groups=source_rows(values), generator_url=REPOSITORY_URL + "/blob/" + generator_commit(values) + "/" + GENERATOR)

    @router.post("/reviewer/enter")
    def enter(request: Request):
        ident(request)
        request.session.update(user="inspector", reviewer=True)
        return RedirectResponse("/bench", 303)

    @router.post("/reviewer/lot-book")
    def lot_book(request: Request):
        ident(request)
        request.session.update(user="lead", reviewer=True)
        return RedirectResponse("/register", 303)

    return router
