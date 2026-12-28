import csv
import io
import os
import secrets
from dataclasses import asdict
from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exception_handlers import http_exception_handler, request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from jinja2 import Environment, FileSystemLoader, select_autoescape
from openpyxl import Workbook
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.gzip import GZipMiddleware
from starlette.middleware.sessions import SessionMiddleware

from .db import session
from .domain import INSPECTORS, SETTLERS, RuleError, counts, decide, ncr_from_inspection, plan, record_ncr_status, require
from .seed import PARTS, ROLE_HELP, USERS, seed
from .quick_inspection import build_router as quick_inspection_router
from .visurex_app.demo.guards import DemoGuard
from .visurex_app.demo.reset import demo_day
from .visurex_app.demo.seed import PAPER_SAMPLE
from .visurex_app.domain.replacement import replacement_result
from .visurex_app.security import SecurityHeaders
from .visurex_app import __version__
from .visurex_app.scoring.browser_onnx import BrowserPayload, load_manifest, validate_browser_score
from .visurex_app.scoring.tags import Part, tag_for
from .visurex_app.settings import Settings

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
# Hosted (Vercel, or VISUREX_HOSTED=1 for the browser tests): only the reviewer pages are open.
HOSTED = bool(os.environ.get("VERCEL")) or os.environ.get("VISUREX_HOSTED") == "1"
BEHIND_PROXY = HOSTED or os.environ.get("VISUREX_BEHIND_PROXY") == "1"
app = FastAPI()
app.add_middleware(DemoGuard, writes=30 if HOSTED else int(os.environ.get("VISUREX_DEMO_MAX_WRITES", "30")))
app.add_middleware(SessionMiddleware, secret_key=os.environ.get("VISUREX_SESSION_KEY", secrets.token_hex(32)),
                   same_site="lax", https_only=BEHIND_PROXY)
app.add_middleware(SecurityHeaders, demo=True)
# Text responses (pages, CSS, JS, JSON) go out gzip-compressed when the browser accepts it; Vercel's edge
# adds Brotli in front. Images and fonts are already compressed and stay below the size test or skip it.
BINARY = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico", ".woff2", ".onnx", ".wasm", ".bin")


class TextGZip:
    """gzip for text only: images, fonts, model and runtime binaries are passed through untouched."""
    def __init__(self, app):
        self.app, self.gzip = app, GZipMiddleware(app, minimum_size=1024)

    async def __call__(self, scope, receive, send):
        path = scope.get("path", "").lower() if scope["type"] == "http" else ""
        if path and not path.endswith(BINARY) and not path.startswith(("/try/img/", "/try/test/")):
            return await self.gzip(scope, receive, send)
        return await self.app(scope, receive, send)


app.add_middleware(TextGZip)
STATIC_IMMUTABLE = "public, max-age=31536000, immutable"


def static_cache(path, query):
    """Cache-Control for /static, the same rule as vercel.json: versioned (?v=) files and fonts are
    immutable for a year; everything else is cached for a day."""
    if "v=" in query or path.startswith("/static/fonts/"):
        return STATIC_IMMUTABLE
    return "public, max-age=86400"


@app.middleware("http")
async def static_cache_headers(request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/static/") and response.status_code == 200:
        response.headers["Cache-Control"] = static_cache(request.url.path, request.url.query)
    return response
DEMO_ASSETS = HERE / "visurex_app"
env = Environment(loader=FileSystemLoader(DEMO_ASSETS / "templates"), autoescape=select_autoescape())
if os.environ.get("VISUREX_DEMO_DIR"):
    # Browser tests: serve a fixture demo folder (packs, model) in place of static/demo.
    app.mount("/static/demo", StaticFiles(directory=os.environ["VISUREX_DEMO_DIR"]), name="demo-fixture")
app.mount("/static", StaticFiles(directory=DEMO_ASSETS / "static"), name="demo-static")
# Hosted reviewer build: every route of the old demo (bench, register, lot book, classic single-photo page,
# sign-in) is closed. Part and bench pages land on Try it step 1, everything else on the overview.
OLD_TO_TRY = {"register", "register.xlsx", "part", "parts", "bench"}
OLD_FIRST = {"register", "register.xlsx", "parts", "part", "station", "settle", "handover", "audit", "import", "lot",
             "today", "about", "welcome", "quick-inspection", "reports", "record", "decision", "sort", "action",
             "signout", "sample-score", "demo-images"}
OLD_PREFIX = ("bench", "ncr", "signin", "classic", "plant")
OLD_EXACT = {"/sample-check/classic", "/reviewer/enter", "/reviewer/lot-book"}


def old_route(path):
    """Where a closed old-demo path goes in the hosted build, or None for a reviewer path."""
    clean = "/" + path.strip("/")
    first = clean.split("/")[1]
    if clean in OLD_EXACT or first in OLD_FIRST or first.startswith(OLD_PREFIX):
        return "/try?step=1" if first in OLD_TO_TRY or first.startswith("bench") else "/"
    return None


@app.middleware("http")
async def close_old_demo(request, call_next):
    if HOSTED:
        target = old_route(request.url.path)
        if target:
            return RedirectResponse(target, 302)
    return await call_next(request)


from .visurex_app.reviewer import load_results  # noqa: E402

ERRORS = {
    404: ("Page not found", "This page is not part of the VisureX reviewer preview. The review has four pages; pick one below."),
    403: ("This page is closed", "The reviewer preview does not open this page. Everything a reviewer needs is on the four pages below."),
}


def wants_page(request):
    return HOSTED or "text/html" in request.headers.get("accept", "")


def error_page(code):
    heading, text = ERRORS.get(code, ("Something went wrong", "This page could not be shown. The four review pages below still work."))
    return HTMLResponse(env.get_template("reviewer/error.html").render(
        code=code, heading=heading, text=text, title=heading, page="evidence pg-error", step=0,
        results=load_results(),  # T-B19: the shared reviewer footer (benchmarks, licences, sources)
        description="This page is not part of the VisureX reviewer preview. The review has four pages: "
                    "Overview, Results & method, Try it and Evidence.",
        routes=[("/", "Overview"), ("/results", "Results & method"), ("/try", "Try it"), ("/evidence", "Evidence")]),
        status_code=code, headers={"Cache-Control": "no-store"})


@app.exception_handler(StarletteHTTPException)
async def branded_http_error(request, error):
    # Browsers (and every request in the hosted build) get a page in the reviewer look, never raw JSON.
    if wants_page(request) and error.status_code >= 400:
        return error_page(error.status_code)
    return await http_exception_handler(request, error)


@app.exception_handler(RequestValidationError)
async def branded_validation_error(request, error):
    if wants_page(request):
        return error_page(400)
    return await request_validation_exception_handler(request, error)


@app.exception_handler(500)
async def branded_server_error(request, error):
    if wants_page(request):
        return error_page(500)
    return Response("Internal Server Error", status_code=500)


CLASSIC = Path(os.environ.get("VISUREX_CLASSIC", ROOT / "artifacts/onboarding/dist"))


@app.get("/classic", include_in_schema=False)
def classic():
    return RedirectResponse("/classic/index.html" if HOSTED else "/classic/", 308)


if not HOSTED:
    @app.get("/classic/{asset:path}", include_in_schema=False)
    def classic_asset(asset):
        path = (CLASSIC / (asset or "index.html")).resolve()
        if not path.is_relative_to(CLASSIC.resolve()) or not path.is_file():
            raise HTTPException(404, "Classic assets are installed separately. See app/README.md.")
        return FileResponse(path)


def ident(request):
    epoch = demo_day().isoformat()
    if request.session.get("epoch") != epoch:
        request.session.clear()
        request.session["epoch"] = epoch
    return request.session.setdefault("id", secrets.token_urlsafe(24))


def actor(request):
    ident(request)
    user = request.session.get("user")
    if user not in USERS:
        raise HTTPException(403, "Choose a demo role first.")
    return user


def page(request, screen, state=None, **context):
    ident(request)
    template = env.get_template("page.html")
    return HTMLResponse(template.render(screen=screen, state=state, parts=PARTS, users=USERS, role_help=ROLE_HELP,
        reviewer_session=request.session.get("reviewer", False), user=request.session.get("user"), today=demo_day().isoformat(), hosted=HOSTED, mode="demo",
        sample_csv=PAPER_SAMPLE,
        tab=request.query_params.get("tab", "Checks"), error=request.query_params.get("error"),
        message=request.query_params.get("message"), filters=request.query_params, **context),
        headers={"Cache-Control": "no-store"})


def redirect(path):
    return RedirectResponse(path, 303)


app.include_router(quick_inspection_router(ident, page, redirect))


from .visurex_app.routes.reviewer import build_router as reviewer_router
app.include_router(reviewer_router(ident, env))


@app.get("/")
@app.get("/welcome")
def home(request: Request):
    ident(request)
    return page(request, "home")


@app.get("/favicon.ico", include_in_schema=False)
@app.get("/favicon.svg", include_in_schema=False)
def favicon():
    # Browsers ask for /favicon.ico on every page; answer with the SVG mark instead of a 404.
    return FileResponse(DEMO_ASSETS / "static/favicon.svg", media_type="image/svg+xml",
                        headers={"Cache-Control": "public, max-age=86400"})


@app.get("/apple-touch-icon.png", include_in_schema=False)
@app.get("/apple-touch-icon-precomposed.png", include_in_schema=False)
def apple_touch_icon():
    # iOS asks for the root path even when the page links /static/icons/apple-touch-icon.png.
    return FileResponse(DEMO_ASSETS / "static/icons/apple-touch-icon.png", media_type="image/png",
                        headers={"Cache-Control": "public, max-age=86400"})


@app.get("/healthz")
def health():
    return {"ok": True, "mode": "demo", "version": __version__}


@app.post("/signout")
def signout(request: Request):
    request.session.pop("user", None)
    return redirect("/")


@app.get("/about")
def about(request: Request):
    return page(request, "about")


@app.get("/sample-check/classic")
def sample_check(request: Request, engine: str = ""):
    stub = not HOSTED and engine == "stub"
    manifest = load_manifest(stub=stub)
    if manifest and not stub:
        manifest = {
            "model_sha256": manifest["model_sha256"], "encoder": manifest["encoder"], "scorer": manifest["scorer"],
            "views": {
                name: {
                    "version": view["version"], "bank": view["bank"], "samples": {
                        key: {"file": item["file"]} for key, item in view["samples"].items()
                    },
                } for name, view in manifest["views"].items()
            },
        }
    ident(request)
    return HTMLResponse(env.get_template("sample_scoring.html").render(
        mode="demo", screen="sample check", demo_manifest=manifest, scoring_stub=stub,
    ), headers={"Cache-Control": "no-store"})


@app.get("/station/replacement")
def sample_station_replacement(request: Request, run: str = ""):
    actor(request)
    steady = replacement_result([0.1] * 10, [0.7] * 10)
    moved = replacement_result([0.1, 0.6] * 5, [0.7] * 10)
    return page(request, "station-replacement", sample_trial=steady if run else None,
                failed_trial=moved)


@app.post("/sample-score")
def sample_score(request: Request, payload: BrowserPayload):
    stub = not HOSTED and payload.stub
    manifest = load_manifest(stub=stub)
    try:
        raw, recipe = validate_browser_score(payload, manifest, Settings(mode="demo"))
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    tag = tag_for(raw, recipe, Part())
    with session(ident(request), write=True) as state:
        state["sample_result"] = {
            "sample": payload.sample, "recipe_version": recipe.version, "kind": tag.kind,
            "trust": raw.trust, "score": raw.score, "stub": stub,
        }
    return asdict(tag)


@app.post("/signin/{role}")
def signin(request: Request, role: str):
    if role not in USERS:
        raise HTTPException(404)
    ident(request)
    request.session["user"] = role
    return redirect("/today")


def get_lot(state, key):
    if key not in state["lots"]:
        raise HTTPException(404, "Lot not found")
    return state["lots"][key]


def register_rows(state, filters):
    return sorted(((key, lot) for key, lot in state["lots"].items()
        if (not filters.get("part") or lot["part"] == filters["part"])
        and (not filters.get("q") or filters["q"].casefold() in f"{key} {lot['part']} {lot['actor']}".casefold())
        and (not filters.get("status") or lot["status"] == filters["status"])
        and (not filters.get("start") or lot["day"] >= filters["start"])
        and (not filters.get("end") or lot["day"] <= filters["end"])),
        key=lambda item: (item[1]["day"], item[0]), reverse=True)


@app.get("/register.xlsx")
def export(request: Request):
    actor(request)
    with session(ident(request)) as state:
        book = Workbook()
        sheet = book.active
        sheet.title = "Sample data"
        sheet.append(["Lot","Date","Part","Qty","Sampled","Flags","Defects","Decision","Inspector","Minutes","NCR","Recipe","Entered after"])
        for key, lot in register_rows(state, request.query_params):
            row = [key, lot["day"], lot["part"], lot["qty"], lot["sampled"], lot["flags"], lot["defects"],
                lot["status"], lot["actor"], lot["minutes"], lot.get("ncr"), lot["recipe"], lot["after"]]
            sheet.append(["'"+v if isinstance(v,str) and v.startswith(("=", "+", "-", "@")) else v for v in row])
        stream = io.BytesIO()
        book.save(stream)
    return Response(stream.getvalue(), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="visurex-sample-register.xlsx"'})


@app.get("/{screen}")
def dashboard(request: Request, screen: str):
    if screen not in {"today","bench","register","parts","import","station","ncr","settle","handover","reports","audit"}:
        raise HTTPException(404)
    user = actor(request)
    allowed = {"bench": INSPECTORS, "import":{"lead","owner"}, "settle": SETTLERS, "reports":{"owner"}, "audit":{"owner","lead"}}
    if screen in allowed and user not in allowed[screen]:
        raise HTTPException(403)
    with session(ident(request)) as state:
        return page(request, screen, state, rows=register_rows(state,request.query_params))


@app.get("/{screen}/{key}")
def detail(request: Request, screen: str, key: str):
    user = actor(request)
    if screen == "bench" and key == "LOT-DEMO-01":
        return redirect("/bench/L-115")
    with session(ident(request)) as state:
        if screen == "lot":
            lot = get_lot(state, key)
            return page(request, screen, state, key=key, lot=lot)
        if screen == "part" and (key in PARTS or key in state["imported"]):
            part = PARTS.get(key, (state["imported"].get(key),"Manual","Imported for manual inspection","Visual check","by eye",False,None,0))
            return page(request, screen, state, key=key, part=part)
        if screen == "record" and key in state["ncrs"]:
            return page(request, screen, state, key=key, ncr=state["ncrs"][key])
        if screen in {"bench","decision","sort","audit"}:
            allowed = {"sort":{"lead"},"audit":{"lead","owner"}}.get(screen,INSPECTORS)
            if user not in allowed:
                raise HTTPException(403)
            lot = get_lot(state,key)
            n, ac = plan(lot)
            defects, pending = counts(lot)
            waiting = sum(w["lot"] == key for w in state["waiting"])
            return page(request, screen, state, key=key, lot=lot, n=n, ac=ac,
                defects=defects, pending=pending, waiting=waiting)
    raise HTTPException(404)


def mutate(state, user, action, key, form):
    if action == "reset":
        require(user, {"owner"})
        state.clear()
        state.update(seed())
        return "/today"
    if action == "import":
        require(user, {"lead","owner"})
        source = form.get("csv", "").replace("\r\n", "\n").strip()
        if source != PAPER_SAMPLE:
            raise RuleError("The demo imports only its bundled sample parts.")
        reader = csv.DictReader(io.StringIO(source))
        incoming = {}
        for row in reader:
            code = (row.get("part_no") or "").strip()
            name = (row.get("name") or "").strip()
            if not code or not name or len(code)>32 or len(name)>100 or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for c in code):
                raise RuleError("Use part_no and name columns. Each part number needs letters, digits, hyphens or underscores.")
            if code in PARTS or code in incoming or code in state["imported"]:
                raise RuleError("A part number is repeated.")
            incoming[code] = name
        if not incoming or len(incoming)>200:
            raise RuleError("Enter a CSV with 1 to 200 parts.")
        state["imported"].update(incoming)
        return "/parts"
    if action == "paper-sample":
        require(user, {"lead"})
        original = state["lots"].get("L-110")
        if not original:
            raise RuleError("Reset the demo to restore its sample paper record.")
        state["lots"].setdefault("L-117", dict(original, after=True))
        return "/lot/L-117"
    if action in {"settle","waiting"}:
        require(user,SETTLERS)
        call = form.get("call")
        if action == "settle" and call in {"Inspector right","Camera right","Unclear"}:
            state["queue"] = [row for row in state["queue"] if str(row["id"]) != key]
        elif action == "waiting" and call in {"Defect","Okay"}:
            row = next((w for w in state["waiting"] if str(w["id"])==key), None)
            if row:
                if row["piece"] is not None:
                    state["lots"][row["lot"]]["pieces"][row["piece"]]["call"] = call
                state["waiting"].remove(row)
        else:
            raise RuleError("Choose a valid resolution.")
        return "/settle"
    if action in {"handover-sign","handover-accept"}:
        require(user,SETTLERS)
        field = "signed" if action == "handover-sign" else "accepted"
        state["handover"][field] = USERS[user][0]
        if field == "signed":
            state["handover"]["notes"] = form.get("notes","")[:300]
            state["handover"]["accepted"] = None
        return "/handover"
    if action.startswith("recipe-"):
        draft = state["recipe_draft"]
        if action == "recipe-create":
            require(user,{"lead"})
            state["recipe_draft"] = {"author":user,"note":form.get("note","")[:200],"approved":False}
        elif action == "recipe-approve":
            require(user,{"lead","owner"})
            if not draft or draft["author"] == user:
                raise RuleError("A recipe needs an independent signer. You cannot approve your own draft.")
            draft["approved"] = True
            state["recipe"] = f"Draft by {USERS[draft['author']][0]}, co-signed by {USERS[user][0]}"
        return "/part/W-12?tab=Evidence"
    if action in {"submit-ncr","contain","reinspect"}:
        require(user,{"lead"})
        ncr = state["ncrs"].get(key)
        if not ncr:
            raise HTTPException(404)
        if action == "submit-ncr" and ncr["status"] == "Draft" and form.get("confirm") == "yes":
            ncr.update(suggested=False, containment=form.get("containment","")[:300])
            record_ncr_status(ncr, "Open", user)
        elif action == "contain" and ncr["status"] == "Open":
            record_ncr_status(ncr, "Containment", user)
        elif action == "reinspect" and ncr["status"] == "Containment":
            if not ncr["reinspection"]:
                source = state["lots"][ncr["lot"]]
                lot_key = f"R-{key}"
                state["lots"][lot_key] = dict(part=source["part"], qty=source.get("sort",[0,4])[1] or 1,
                    day=str(date.today()), status="Ready", sampled=0, defects=0, flags=0, actor="Kiran",
                    minutes=None,supplier=source["supplier"],recipe=source["recipe"],after=False,pieces=[],reinspect=key,ncr=key)
                ncr["reinspection"] = lot_key
            return "/bench/"+ncr["reinspection"]
        else:
            raise RuleError("Confirm suggested fields and follow the NCR steps in order.")
        return "/record/"+key
    lot = get_lot(state,key)
    if action in {"sort","sort-finish"}:
        require(user,{"lead"})
        if action == "sort" and lot["status"] == "On hold":
            lot["status"] = "Sorting"
            return "/sort/"+key
        if action == "sort-finish":
            try:
                values = [int(form.get(field,"")) for field in ("good","defect","unsure")]
            except ValueError as error:
                raise RuleError("Enter whole numbers for the sort counts.") from error
            if min(values)<0:
                raise RuleError("Sort counts cannot be negative.")
            return "/record/"+ncr_from_inspection(state,key,values,user)
        raise RuleError("Only a held lot can be sent to sort.")
    require(user, INSPECTORS)
    if action == "decide":
        decide(state,key,user)
        return "/decision/"+key
    if lot["status"] not in {"Ready","Checking"}:
        raise RuleError("This lot has left the bench.")
    n, _ = plan(lot)
    pieces = lot["pieces"]
    current = pieces[-1] if pieces else None
    if action == "capture":
        if len(pieces)>=n or current and current["call"] is None:
            raise RuleError("Check the current piece first.")
        tag = "Manual"
        source = "Sample verdict"
        if lot["part"] == "W-12" and not lot.get("reinspect"):
            tag = "Look here" if len(pieces)==8 else "Looks normal"
        pieces.append({"tag":tag,"call":None,"source":source,"seq":len(pieces)+1})
        lot.update(status="Checking",actor=USERS[user][0])
    elif action == "record" and current and current["call"] is None:
        call = form.get("call")
        if call == "Retry" and current["tag"]=="Retake":
            pieces.pop()
        elif call == "Not sure":
            current["call"] = "Waiting"
            next_id = max((r["id"] for r in state["waiting"]),default=0)+1
            state["waiting"].append({"id":next_id,"lot":key,"piece":len(pieces)-1})
        elif call == "Defect" and current["tag"]!="Retake":
            current["call"] = call
        elif call == "Okay" and form.get("confirmed")=="yes" and current["tag"]!="Retake":
            current["call"] = call
        elif call == "Glanced: no issue" and current["tag"]=="Looks normal":
            current["call"] = call
        else:
            raise RuleError("Confirm the piece on the bench before advancing.")
    elif action == "undo" and pieces and form.get("reason") in {"Wrong piece","Entry error"}:
        state["waiting"] = [w for w in state["waiting"] if not (w["lot"]==key and w["piece"]==len(pieces)-1)]
        pieces.pop()
    else:
        raise RuleError("Choose a valid bench action.")
    return "/bench/"+key


@app.post("/action/{action}/{key}")
async def operate(request: Request, action: str, key: str):
    user = actor(request)
    form = await request.form()
    try:
        with session(ident(request), write=True) as state:
            destination = mutate(state,user,action,key,form)
            state["audit"].append({"role":user,"action":action,"record":key,"day":str(date.today())})
    except RuleError as error:
        if not request.headers.get("HX-Request") and form.get("return_to","").startswith("/") and not form["return_to"].startswith("//"):
            from urllib.parse import urlencode
            path = form["return_to"].split("?")[0]
            return redirect(path+"?"+urlencode({"error":str(error)}))
        return HTMLResponse(str(error), status_code=409)
    if request.headers.get("HX-Request"):
        return Response(headers={"HX-Redirect": destination})
    return redirect(destination)
