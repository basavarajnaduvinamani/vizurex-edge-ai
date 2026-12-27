"""Read-only reviewer pages and explicit entry into the seeded demo."""
import json
from pathlib import Path
from urllib.parse import quote, urlencode
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from .. import reviewer as reviewer_data
from ..reviewer import load_results
from ..reviewer import demo_pack
from ..reviewer.demo_pack import load_pack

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
    ("Shadowing", "VisureX scores each piece in silence. Its calls are compared with the inspector's, never shown."),
    ("Assisting", "VisureX shows \"Look here\" to the inspector, who still decides."),
]
LADDER = [name for name, _ in LADDER_NOTES]
EXPLORE = {"screw": "MVTec screw", "ksdd2": "KolektorSDD2"}
TYPE_NAMES = {"manipulated_front": "Manipulated front", "scratch_head": "Scratch head", "scratch_neck": "Scratch neck",
              "thread_side": "Thread side", "thread_top": "Thread top"}


REPOSITORY_URL = "https://github.com/basavarajnaduvinamani/vizurex-edge-ai"


def source_url(values, key):
    """Where a number comes from: its file at the recorded commit, or its row on /sources for a rule or formula."""
    row = values[key]
    if row["source"].startswith(("rule:", "computed:")):
        return "/sources#k-" + key
    return REPOSITORY_URL + "/blob/" + row["source_commit"] + "/" + row["source"]


def source_rows(values):
    """Every results.json key for the /sources page: grouped by its first part, in key order."""
    groups = {}
    for key in sorted(values):
        row = values[key]
        kind = "file" if not row["source"].startswith(("rule:", "computed:")) else row["source"].split(":", 1)[0]
        text = row["source"].split(":", 1)[1] if kind != "file" else row["source"]
        groups.setdefault(key.split(".", 1)[0], []).append(dict(
            key=key, kind=kind, text=text, label=row.get("label", ""), commit=row["source_commit"],
            link=(REPOSITORY_URL + "/blob/" + row["source_commit"] + "/" + row["source"]) if kind == "file"
            else (REPOSITORY_URL + "/blob/" + row["source_commit"] + "/app/scripts/build_results_json.py")))
    order = ["mvtec", "screw", "prereg", "probe", "evidence", "fa", "ksdd2", "explore", "breakdown", "latency",
             "model", "tryit", "samples", "calib", "try", "live", "bottle", "kdemo", "text"]
    return dict(sorted(groups.items(), key=lambda g: (order.index(g[0]) if g[0] in order else len(order), g[0])))


def live_run(values):
    """The in-browser run, only when the model pack is on disk and parity.json passed on every sample."""
    if values.get("live.parity_ok", {}).get("value") != "true" or "live.download_mb" not in values:
        return None
    if not (demo_pack.PACK_DIR / "model" / "bank.json").is_file():
        return None
    return dict(model=demo_pack.URL + "model/",
                bytes=values["live.model_bytes"]["value"] + values["live.runtime_bytes"]["value"])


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
    return dict(rung="Shadowing", met=met, defects_met=defects_met, good_met=good_met, ladder=LADDER,
                label="Shadowing — requirements not met" if not met else "Shadowing — replay only, not a live run")


def build_router(ident, env):
    router = APIRouter()
    # Every template (also the htmx partial) can link a number to its source.
    env.globals["source_url"] = lambda key: source_url(load_results(), key)
    env.globals["ladder_notes"] = dict(LADDER_NOTES)
    env.globals["ladder"] = LADDER

    def render(step, title, template="reviewer/stub.html", page="stub", **extra):
        extra.setdefault("pack", load_pack())
        values = load_results()
        return HTMLResponse(env.get_template(template).render(
            step=step, title=title, page=page, routes=ROUTES, results=values, paper_url=PAPER_URL, **extra,
            repository_url=REPOSITORY_URL, evidence_url=lambda key: source_url(values, key)))

    @router.get("/")
    def landing():
        return render(1, "Overview", "reviewer/landing.html", "landing")

    @router.get("/results")
    def results():
        values = load_results()
        # Hardest of 15: every MVTec category, lowest AUROC first.
        cats = sorted((k for k in values if k.startswith("mvtec.cat.")), key=lambda k: (values[k]["value"], k))
        ksdd2 = [c for c in ("k8", "k16", "k64", "full") if f"ksdd2.{c}.auroc" in values]
        # Threshold explorer: only datasets whose per-image scores are merged (results.json and explorer.json).
        explorer = reviewer_data.load_explorer() or {}
        explore = [d for d in EXPLORE if f"explore.{d}.threshold" in values and d in explorer]
        types = sorted({k.split(".")[2] for k in values if k.startswith("breakdown.") and k.endswith(".recall")})
        pack = load_pack()
        misses = [s for s in pack.samples if not s["good"] and not s["flagged"]] if pack.state == "ok" else []
        latency = latency_rows(values)
        return render(2, "Results & method", "reviewer/results.html", "results", cats=cats, ksdd2=ksdd2,
                      explore=explore, explore_names=EXPLORE, types=types, type_names=TYPE_NAMES, misses=misses,
                      latency=latency, pack=pack)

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
        query += [(k, v) for k, v in (("sample", sample), ("part", part)) if v]
        return RedirectResponse("/try" + ("?" + urlencode(query) if query else ""), 307)

    @router.get("/try")
    def try_it(request: Request, step: str = "1", sample: str = "", view: str = "heat", part: str = "screw",
               choice: str = "", reveal: str = ""):
        values = load_results()
        n = int(step) if step.isdigit() and 1 <= int(step) <= len(TRY_STEPS) else 1
        others = demo_parts(values)
        screw = load_pack()
        pack = others[part] if n == 5 and part in others else screw
        selected = pack.get(sample) or next(iter(pack.samples), None)
        parts = [("screw", demo_pack.PARTS["screw"])] + [(k, demo_pack.PARTS[k]) for k in others]
        ref_names, ref_images = demo_pack.load_refs()
        extra = dict(
            n=n, steps=TRY_STEPS, pack=pack, screw=screw, sel=selected, mode="img" if view == "img" else "heat",
            parts=parts, kp=pack.info["prefix"], choice=choice if choice in CHOICES else "", choices=CHOICES,
            # The ground-truth label stays hidden until the inspector decides (or a link asks to show it).
            revealed=choice in CHOICES or reveal == "1",
            ref_names=ref_names, ref_images=ref_images, trust=trust_status(values), live=live_run(values))
        if request.headers.get("HX-Request") == "true":
            # htmx swap: only the flow block (hx-select picks #flow from it).
            return HTMLResponse(env.get_template("reviewer/_try_flow.html").render(
                results=values, routes=ROUTES, **extra))
        return render(3, "Try it", "reviewer/try.html", "tryit", **extra)

    @router.get("/evidence")
    def evidence():
        checks = json.loads(CHECKS.read_text(encoding="utf-8"))
        return render(4, "Evidence", "reviewer/evidence.html", "evidence", checks=checks)

    @router.get("/sources")
    def sources():
        values = load_results()
        return render(0, "Sources", "reviewer/sources.html", "evidence pg-sources", groups=source_rows(values))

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
