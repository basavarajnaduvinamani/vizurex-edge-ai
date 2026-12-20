"""Signed session state and authorization dependencies for plant routes."""

from datetime import datetime, timezone

from fastapi import Depends, HTTPException, Request

from .permissions import permits
from .pins import verify_pin


def active_user(request: Request):
    user_id = request.session.get("user_id")
    if user_id is None:
        raise HTTPException(403, "Sign in first.")
    with request.app.state.database.connection() as conn:
        user = conn.execute(
            "SELECT id,name,role,lead_pin_hash FROM user WHERE id=? AND plant_id=? AND active=1",
            (user_id, request.app.state.settings.plant_id),
        ).fetchone()
    if user is None or user["role"] != request.session.get("role"):
        raise HTTPException(403, "Sign in again.")
    return user


def require_role(*roles: str):
    def dependency(user=Depends(active_user)):
        if user["role"] not in roles:
            raise HTTPException(403, "This role cannot open that page.")
        return user
    return dependency


def require_lead_pin(request: Request, pin: str):
    user = active_user(request)
    if not permits(user["role"], "decide_held_lot") or not verify_pin(pin, user["lead_pin_hash"], digits=6):
        raise HTTPException(403, "A QA lead must confirm with their lead PIN.")
    return user


def set_user(request: Request, user_id: int, role: str) -> None:
    request.session.update(user_id=user_id, role=role, issued_at=datetime.now(timezone.utc).isoformat())


def clear_user(request: Request, *, keep_lot: bool) -> None:
    lot = request.session.get("lot_id")
    request.session.clear()
    if keep_lot and lot is not None:
        request.session["lot_id"] = lot
