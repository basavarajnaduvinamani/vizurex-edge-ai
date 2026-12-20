"""ASGI factory for the demo and private plant modes."""

from fastapi import FastAPI
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import __version__
from ._repo import add_repo_root
from .settings import Settings


def create_app(settings: Settings) -> FastAPI:
    app = FastAPI()
    app.state.settings = settings

    @app.get("/healthz")
    def health():
        return {"ok": True, "mode": settings.mode, "version": __version__}

    if settings.mode == "plant":
        add_repo_root()
        from backend.network import ApiAccess, NetworkPolicy

        policy = NetworkPolicy(lan_ip=settings.public_host or None, access_key=settings.secret_key)
        app.add_middleware(ApiAccess, policy=policy)
        app.add_middleware(TrustedHostMiddleware, allowed_hosts=policy.hosts)
    else:
        from app.main import app as demo

        app.mount("/", demo)

    return app
