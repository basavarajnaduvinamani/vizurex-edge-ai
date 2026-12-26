"""Read-only reviewer pages and explicit entry into the seeded demo."""
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from ..reviewer import load_results

ROUTES = [("/", "Overview"), ("/results", "Results & method"),
          ("/sample-check", "Try it"), ("/evidence", "Evidence")]


def build_router(ident, env):
    router = APIRouter()

    def render(step, title, template="reviewer/stub.html"):
        return HTMLResponse(env.get_template(template).render(
            step=step, title=title, routes=ROUTES, results=load_results(),
            repository_url="https://github.com/basavarajnaduvinamani/vizurex-edge-ai",
            evidence_url=lambda key: "https://github.com/basavarajnaduvinamani/vizurex-edge-ai/blob/" + load_results()[key]["source_commit"] + "/" + load_results()[key]["source"]))

    @router.get("/")
    def landing():
        return render(1, "Overview", "reviewer/landing.html")

    @router.get("/results")
    def results():
        return render(2, "Results & method", "reviewer/results.html")

    @router.get("/evidence")
    def evidence():
        return render(4, "Evidence")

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
