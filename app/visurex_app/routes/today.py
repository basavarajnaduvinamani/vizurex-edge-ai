"""Plant Today page and persisted first-run checks."""

from datetime import datetime, time, timezone

from fastapi import APIRouter, Depends, Request

from ..auth.routes import render
from ..auth.session import active_user
from .register import IST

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
        station = conn.execute(
            """SELECT 1 FROM station s JOIN station_trial t ON s.id=t.station_id AND s.plant_id=t.plant_id
               WHERE s.plant_id=? AND s.config_hash=t.config_hash AND t.passed=1 AND t.id=(
                   SELECT max(id) FROM station_trial WHERE plant_id=s.plant_id
                   AND station_id=s.id AND config_hash=s.config_hash) LIMIT 1""", (plant_id,),
        ).fetchone()
        held = conn.execute("SELECT id,lot_no FROM lot WHERE plant_id=? AND status='held' ORDER BY id",
                            (plant_id,)).fetchall()
        waiting = conn.execute(
            "SELECT COUNT(*) FROM piece WHERE plant_id=? AND call='unsure' AND undone_reason IS NULL",
            (plant_id,),
        ).fetchone()[0]
        cutover = conn.execute("SELECT COUNT(*) FROM lot WHERE plant_id=? AND paper_matched=1",
                               (plant_id,)).fetchone()[0]
        start = datetime.combine(datetime.now(IST).date(), time.min, IST).astimezone(timezone.utc)
        current = conn.execute(
            "SELECT id,lot_no,paper_matched FROM lot WHERE plant_id=? AND opened_at>=? ORDER BY id",
            (plant_id, start.isoformat()),
        ).fetchall()
    return render(request, "plant.html", person=user, lot_id=request.session.get("lot_id"),
                  ready={"parts": bool(parts), "users": bool(people), "lots": bool(lots), "station": bool(station)},
                  held=held, waiting=waiting, cutover=cutover, today_lots=current)
