"""Plant sign-in and user administration routes."""

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from .. import audit
from ..repository import Repository
from .permissions import ROLE_PERMISSIONS
from .pins import SignInError, hash_pin, sign_in
from .session import active_user, clear_user, require_role, set_user

router = APIRouter()


def render(request, template, **context):
    return HTMLResponse(
        request.app.state.templates.get_template(template).render(mode="plant", **context),
        headers={"Cache-Control": "no-store"},
    )


def _people(request, *, active_only):
    suffix = "AND active=1" if active_only else ""
    with request.app.state.database.connection() as conn:
        return conn.execute(
            f"SELECT id,name,photo_sha,role,active FROM user WHERE plant_id=? {suffix} ORDER BY name,id",
            (request.app.state.settings.plant_id,),
        ).fetchall()


@router.get("/signin")
def signin_page(request: Request):
    return render(request, "signin.html", people=_people(request, active_only=True))


@router.post("/signin")
def signin_submit(request: Request, user_id: int = Form(), pin: str = Form()):
    try:
        role = sign_in(request.app.state.database, request.app.state.settings.plant_id, user_id, pin)
    except SignInError as error:
        response = render(request, "signin.html", people=_people(request, active_only=True),
                          error=str(error), failed_id=user_id)
        response.status_code = 403
        return response
    clear_user(request, keep_lot=True)
    set_user(request, user_id, role)
    return RedirectResponse("/today", 303)


@router.post("/switch")
def switch(request: Request):
    clear_user(request, keep_lot=True)
    return RedirectResponse("/signin", 303)


@router.post("/signout")
def signout(request: Request):
    clear_user(request, keep_lot=False)
    return RedirectResponse("/signin", 303)


@router.get("/today")
def today(request: Request, user=Depends(active_user)):
    return render(request, "plant.html", person=user, lot_id=request.session.get("lot_id"))


@router.get("/station/users")
def users_page(request: Request, user=Depends(require_role("lead", "setup"))):
    return render(request, "users.html", people=_people(request, active_only=False),
                  roles=ROLE_PERMISSIONS, person=user)


@router.post("/station/users")
def new_user(request: Request, name: str = Form(), role: str = Form(), pin: str = Form(),
             lead_pin: str = Form(""), user=Depends(require_role("lead", "setup"))):
    if not name.strip() or role not in ROLE_PERMISSIONS or (lead_pin and role != "lead"):
        raise HTTPException(400, "Use a name and an available role.")
    try:
        encoded = hash_pin(pin)
        lead_encoded = hash_pin(lead_pin, digits=6) if lead_pin else None
    except ValueError as error:
        raise HTTPException(400, str(error)) from error
    repository = Repository(request.app.state.database, request.app.state.settings.plant_id)
    repository.add_user(name=name.strip(), role=role, pin_hash=encoded, lead_pin_hash=lead_encoded,
                        actor_id=user["id"])
    return RedirectResponse("/station/users", 303)


@router.post("/station/users/{target}/{action}")
def edit_user(request: Request, target: int, action: str, pin: str = Form(""),
              user=Depends(require_role("lead", "setup"))):
    plant_id = request.app.state.settings.plant_id
    if action == "reset":
        try:
            encoded = hash_pin(pin)
        except ValueError as error:
            raise HTTPException(400, str(error)) from error
        sql = "UPDATE user SET pin_hash=?,failed_tries=0,locked_until=NULL WHERE plant_id=? AND id=?"
        params = (encoded, plant_id, target)
    elif action == "deactivate" and target != user["id"]:
        sql = "UPDATE user SET active=0 WHERE plant_id=? AND id=?"
        params = (plant_id, target)
    else:
        raise HTTPException(400, "Choose a different person or action.")
    with request.app.state.database.transaction() as conn:
        if conn.execute(sql, params).rowcount != 1:
            raise HTTPException(404, "Person not found.")
        audit.record(conn, plant_id, user["id"], action, "user", target, {})
    return RedirectResponse("/station/users", 303)
