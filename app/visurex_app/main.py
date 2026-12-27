"""ASGI factory for the demo and private plant modes."""

from contextlib import asynccontextmanager
from pathlib import Path
from secrets import token_urlsafe
import os

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from jinja2 import Environment, FileSystemLoader, select_autoescape
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.middleware.sessions import SessionMiddleware

from . import __version__
from ._repo import add_repo_root
from .db import SQLiteDatabase
from .demo.reset import demo_day, reset_if_due
from .migrations import migrate
from .ops.backup import server_lock
from .scoring.engine import engine_for
from .security import SecurityHeaders
from .settings import Settings


def create_app(settings: Settings) -> FastAPI:
    data_dir = settings.data_dir / "demo" if settings.mode == "demo" else settings.data_dir
    database = SQLiteDatabase(data_dir.resolve() / "visurex.sqlite")

    @asynccontextmanager
    async def lifespan(_app):
        if settings.mode == "plant":
            with server_lock(database.path):
                migrate(database)
                try:
                    yield
                finally:
                    close_engine = getattr(_app.state.engine, "close", None)
                    if close_engine:
                        close_engine()
        else:
            reset_if_due(settings, database.path, demo_day())
            yield

    app = FastAPI(lifespan=lifespan)
    app.add_middleware(SecurityHeaders, demo=settings.mode == "demo")
    app.state.settings = settings
    app.state.database = database
    app.state.engine = engine_for(settings)

    @app.get("/healthz")
    def health():
        return {"ok": True, "mode": settings.mode, "version": __version__}

    if settings.mode == "plant":
        add_repo_root()
        from backend.network import ApiAccess, NetworkPolicy
        from .auth.routes import router as auth_router
        from .routes.backups import router as backups_router
        from .routes.bench import router as bench_router
        from .routes.bench_advice import router as bench_advice_router
        from .routes.lot_decision import router as lot_decision_router
        from .routes.parts import router as parts_router
        from .routes.register import router as register_router
        from .routes.station import router as station_router
        from .routes.today import router as today_router

        policy = NetworkPolicy(lan_ip=settings.public_host or None, access_key=settings.secret_key)
        app.add_middleware(ApiAccess, policy=policy)
        app.add_middleware(SessionMiddleware, secret_key=settings.secret_key or token_urlsafe(),
                           session_cookie="visurex_plant", same_site="strict", max_age=28800,
                           https_only=os.environ.get("VISUREX_BEHIND_PROXY") == "1")
        app.add_middleware(TrustedHostMiddleware, allowed_hosts=policy.hosts)
        assets = Path(__file__).resolve().parent
        app.mount("/static", StaticFiles(directory=assets / "static"))
        app.state.templates = Environment(
            loader=FileSystemLoader(assets / "templates"), autoescape=select_autoescape()
        )
        app.include_router(auth_router)
        app.include_router(backups_router)
        app.include_router(bench_router)
        app.include_router(bench_advice_router)
        app.include_router(lot_decision_router)
        app.include_router(parts_router)
        app.include_router(register_router)
        app.include_router(station_router)
        app.include_router(today_router)

        @app.get("/favicon.ico", include_in_schema=False)
        def plant_favicon():
            return FileResponse(assets / "static/favicon.svg", media_type="image/svg+xml")

        @app.get("/", response_class=HTMLResponse)
        def plant_home():
            return app.state.templates.get_template("plant.html").render(mode=settings.mode)

        @app.post("/sample-score")
        def refuse_browser_score():
            raise HTTPException(403, "Plant mode does not accept browser scores.")
    else:
        from app.main import app as demo

        @app.middleware("http")
        async def refresh_demo(request, call_next):
            from starlette.concurrency import run_in_threadpool

            await run_in_threadpool(reset_if_due, settings, database.path, demo_day())
            return await call_next(request)

        app.mount("/demo-images", StaticFiles(directory=data_dir / "images", check_dir=False))
        app.mount("/", demo)

    return app
