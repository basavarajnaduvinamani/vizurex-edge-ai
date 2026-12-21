"""Plant Today page and persisted first-run checks."""

from fastapi import APIRouter, Depends, Request

from ..auth.routes import render
from ..auth.session import active_user

router = APIRouter()


@router.get("/today")
def today(request: Request, user=Depends(active_user)):
    plant_id = request.app.state.settings.plant_id
    with request.app.state.database.connection() as conn:
        parts = conn.execute("SELECT 1 FROM part WHERE plant_id=? LIMIT 1", (plant_id,)).fetchone()
        people = conn.execute(
            "SELECT 1 FROM user WHERE plant_id=? AND active=1 AND role IN ('inspector','senior') LIMIT 1",
            (plant_id,),
        ).fetchone()
        lots = conn.execute("SELECT 1 FROM lot WHERE plant_id=? LIMIT 1", (plant_id,)).fetchone()
        held = conn.execute("SELECT id,lot_no FROM lot WHERE plant_id=? AND status='held' ORDER BY id",
                            (plant_id,)).fetchall()
        waiting = conn.execute(
            "SELECT COUNT(*) FROM piece WHERE plant_id=? AND call='unsure' AND undone_reason IS NULL",
            (plant_id,),
        ).fetchone()[0]
    return render(request, "plant.html", person=user, lot_id=request.session.get("lot_id"),
                  ready={"parts": bool(parts), "users": bool(people), "lots": bool(lots)},
                  held=held, waiting=waiting)
