"""Read-only reviewer pages and explicit entry into the seeded demo."""
import json
from pathlib import Path
from urllib.parse import quote
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from ..reviewer import load_results
from ..reviewer.demo_pack import load_pack

CHECKS = Path(__file__).resolve().parents[1] / "reviewer/checks.json"
PAPER_URL = "https://openaccess.thecvf.com/content_CVPR_2019/html/Bergmann_MVTec_AD_--_A_Comprehensive_Real-World_Dataset_for_Unsupervised_Anomaly_Detection_CVPR_2019_paper.html"
ROUTES = [("/", "Overview"), ("/results", "Results & method"),
          ("/sample-check", "Try it"), ("/evidence", "Evidence")]


def build_router(ident, env):
    router = APIRouter()

    def render(step, title, template="reviewer/stub.html", page="stub", **extra):
        extra.setdefault("pack", load_pack())
        return HTMLResponse(env.get_template(template).render(
            step=step, title=title, page=page, routes=ROUTES, results=load_results(), paper_url=PAPER_URL, **extra,
            repository_url="https://github.com/basavarajnaduvinamani/vizurex-edge-ai",
            evidence_url=lambda key: "https://github.com/basavarajnaduvinamani/vizurex-edge-ai/blob/" + load_results()[key]["source_commit"] + "/" + load_results()[key]["source"]))

    @router.get("/")
    def landing():
        return render(1, "Overview", "reviewer/landing.html", "landing")

    @router.get("/results")
    def results():
        return render(2, "Results & method", "reviewer/results.html", "results")

    @router.get("/sample-check")
    def sample_check(request: Request, sample: str = "", view: str = "heat", engine: str = ""):
        if engine:
            # The old browser-scoring page stays reachable (tests and the e2e spec use it).
            return RedirectResponse("/sample-check/classic?engine=" + quote(engine), 307)
        pack = load_pack()
        selected = pack.get(sample) or next(iter(pack.samples), None)
        mode = "img" if view == "img" else "heat"
        return render(3, "Try it", "reviewer/tryit.html", "tryit", pack=pack, sel=selected, mode=mode)

    @router.get("/evidence")
    def evidence():
        checks = json.loads(CHECKS.read_text(encoding="utf-8"))
        return render(4, "Evidence", "reviewer/evidence.html", "evidence", checks=checks)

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
