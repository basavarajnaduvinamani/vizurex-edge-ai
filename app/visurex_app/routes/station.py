"""Plant station setup, camera preview and recorded re-placement trials."""

import json
from dataclasses import asdict
from math import isfinite

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse, Response

from .. import audit
from ..auth.routes import render
from ..auth.session import require_role
from ..capture.camera import OpenCvCamera, safe_capture
from ..domain.replacement import replacement_result
from ..domain.station import config_hash, verify_station

router = APIRouter()
ADMIN = require_role("lead", "setup")
SETUP = require_role("setup")


def _station(conn, plant_id, station_id):
    row = conn.execute("SELECT * FROM station WHERE plant_id=? AND id=?", (plant_id, station_id)).fetchone()
    if not row:
        raise HTTPException(404, "Station not found.")
    return row


@router.get("/station")
def stations(request: Request, user=Depends(ADMIN)):
    plant_id = request.app.state.settings.plant_id
    with request.app.state.database.connection() as conn:
        rows = conn.execute("SELECT * FROM station WHERE plant_id=? ORDER BY id", (plant_id,)).fetchall()
    return render(request, "plant_stations.html", person=user, rows=rows)


@router.post("/station")
@router.post("/station/{station_id:int}/profile")
def save_station(request: Request, name: str = Form(max_length=100), serial: str = Form(max_length=100),
                 index: int = Form(ge=0), exposure: float = Form(), wb: float = Form(), focus: float = Form(),
                 light: str = Form(max_length=100), jigs: str = Form(max_length=1000),
                 station_id: int | None = None, user=Depends(SETUP)):
    name, serial, light = name.strip(), serial.strip(), light.strip()
    jig_ids = [value.strip() for value in jigs.split(",") if value.strip()]
    if not name or not serial or not light or not jig_ids or not all(map(isfinite, (exposure, wb, focus))):
        raise HTTPException(400, "Enter the serial, light, jig and measured camera controls.")
    plant = request.app.state.settings.plant_id
    with request.app.state.database.transaction() as conn:
        if station_id is None:
            version = 1
        else:
            version = _station(conn, plant, station_id)["profile_version"] + 1
        identity = config_hash(camera_serial=serial, exposure=exposure, wb=wb, focus=focus,
                               light_id=light, jig_ids=jig_ids, profile_version=version)
        fields = (name, serial, index, exposure, wb, focus, light, json.dumps(jig_ids), version, identity)
        if station_id is None:
            duplicate = conn.execute("SELECT id FROM station WHERE plant_id=? AND name=?", (plant, name)).fetchone()
            if duplicate:
                raise HTTPException(409, "This station name is already registered.")
            station_id = conn.execute(
                """INSERT INTO station (name,camera_serial,camera_index,exposure,wb,focus,light_id,jig_ids,
                   profile_version,config_hash,plant_id) VALUES (?,?,?,?,?,?,?,?,?,?,?)""", (*fields, plant),
            ).lastrowid
        else:
            verify_station(conn, plant, station_id, identity, user["id"])
            conn.execute(
                """UPDATE station SET name=?,camera_serial=?,camera_index=?,exposure=?,wb=?,focus=?,
                   light_id=?,jig_ids=?,profile_version=?,config_hash=? WHERE plant_id=? AND id=?""",
                (*fields, plant, station_id),
            )
        audit.record(conn, plant, user["id"], "save_profile", "station", station_id, {"version": version})
    return RedirectResponse(f"/station/{station_id}", 303)


@router.get("/station/{station_id:int}")
def station_detail(request: Request, station_id: int, user=Depends(ADMIN)):
    plant_id = request.app.state.settings.plant_id
    with request.app.state.database.connection() as conn:
        row = _station(conn, plant_id, station_id)
        trials = conn.execute(
            "SELECT * FROM station_trial WHERE plant_id=? AND station_id=? ORDER BY id DESC",
            (plant_id, station_id),
        ).fetchall()
    return render(request, "plant_station.html", person=user, station=row, trials=trials,
                  jigs=", ".join(json.loads(row["jig_ids"])))


@router.get("/station/{station_id:int}/preview")
def preview(request: Request, station_id: int, user=Depends(SETUP)):
    plant_id = request.app.state.settings.plant_id
    database = request.app.state.database
    with database.connection() as conn:
        row = _station(conn, plant_id, station_id)
    factory = getattr(request.app.state, "camera_factory", OpenCvCamera)
    camera = factory(row["camera_index"], row["camera_serial"], row["exposure"], row["wb"], row["focus"])
    frame, error = safe_capture(camera)
    if frame is None:
        request.session["manual_reason"] = error
        raise HTTPException(503, error)
    observed = config_hash(camera_serial=frame.serial, exposure=frame.exposure, wb=frame.white_balance,
                           focus=frame.focus, light_id=row["light_id"], jig_ids=json.loads(row["jig_ids"]),
                           profile_version=row["profile_version"])
    with database.transaction() as conn:
        verified = verify_station(conn, plant_id, station_id, observed, user["id"])
        conn.execute("UPDATE station SET camera_fps=? WHERE plant_id=? AND id=?",
                     (frame.fps, plant_id, station_id))
    if not verified:
        request.session["manual_reason"] = "Camera settings changed. Lots continue by hand."
    return Response(frame.jpeg, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


@router.post("/station/{station_id:int}/replacement")
def trial(request: Request, station_id: int, good: str = Form(max_length=1000),
          defective: str = Form(max_length=1000), user=Depends(SETUP)):
    try:
        values = lambda text: [float(value) for value in text.replace(",", " ").split()]
        good_scores, defective_scores = values(good), values(defective)
        result = replacement_result(good_scores, defective_scores)
    except ValueError as error:
        raise HTTPException(400, "Record ten finite scores for each piece.") from error
    plant_id = request.app.state.settings.plant_id
    with request.app.state.database.transaction() as conn:
        station = _station(conn, plant_id, station_id)
        cursor = conn.execute(
            """INSERT INTO station_trial (plant_id,station_id,config_hash,passed,spread,gap,limit_value,
               score_json,recorded_by) VALUES (?,?,?,?,?,?,?,?,?)""",
            (plant_id, station_id, station["config_hash"], result.passed, result.spread, result.gap,
             result.limit, json.dumps([good_scores, defective_scores]), user["id"]),
        )
        audit.record(conn, plant_id, user["id"], "replacement_trial", "station", station_id,
                     asdict(result) | {"trial": cursor.lastrowid})
    return RedirectResponse(f"/station/{station_id}", 303)
