"""Camera advice for the current piece at a configured plant bench."""

import json
import re
from dataclasses import asdict
from datetime import datetime, timezone
from math import isqrt

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .. import audit
from ..capture.camera import OpenCvCamera, safe_capture
from ..capture.store import store_image
from ..domain.changeover import check_jig, framing_matches
from ..domain.station import verify_station, config_hash
from ..scoring.engine import Quality, RawScore, Recipe, ScoreRequest
from ..scoring.tags import Part, tag_for
from .bench import INSPECTOR, get_lot, progress

router = APIRouter()


class CaptureInput(BaseModel):
    seq: int = Field(gt=0)
    jig: str = Field(max_length=100)


def _recipe(conn, plant, part_id):
    return conn.execute(
        """SELECT r.*, v.jig_id, v.template_sha, s.camera_index,s.camera_serial,s.exposure,s.wb,
           s.focus,s.light_id,s.jig_ids,s.profile_version,s.config_hash,p.critical
           FROM recipe r JOIN view v ON v.id=r.view_id AND v.plant_id=r.plant_id
           JOIN part_check c ON c.id=v.part_check_id AND c.plant_id=v.plant_id
           JOIN part p ON p.id=c.part_id AND p.plant_id=c.plant_id
           JOIN station s ON s.id=r.station_id AND s.plant_id=r.plant_id
           WHERE r.plant_id=? AND p.id=? AND r.approved_at IS NOT NULL AND p.status='assisting'
             AND r.station_profile=s.config_hash
             AND NOT EXISTS(SELECT 1 FROM recipe_station_status x WHERE x.plant_id=r.plant_id AND x.recipe_id=r.id)
           ORDER BY r.version DESC,r.id DESC LIMIT 1""", (plant, part_id),
    ).fetchone()


def _manual(reason):
    return {"kind": "manual", "strength": None, "banner": None, "hidden": False, "reason": reason,
            "pass_cue": False, "image": None, "reference": None, "spot": None}


def _spot(values):
    if not values:
        return None
    size = isqrt(len(values))
    if size * size != len(values):
        return None
    index = max(range(len(values)), key=values.__getitem__)
    return {"x": (index % size + 0.5) / size, "y": (index // size + 0.5) / size}


@router.post("/bench/lot/{lot_id}/advice")
def bench_capture(request: Request, lot_id: int, capture: CaptureInput, user=Depends(INSPECTOR)):
    settings = request.app.state.settings
    plant = settings.plant_id
    database = request.app.state.database
    with database.connection() as conn:
        lot = get_lot(conn, plant, lot_id)
        counts = progress(conn, lot)
        row = _recipe(conn, plant, lot["part_id"])
    if lot["status"] not in {"open", "reopened"} or counts["next_seq"] != capture.seq:
        raise HTTPException(409, "Refresh the lot before taking another photo.")
    if row is None:
        return _manual("AI off: check by hand.")
    try:
        check_jig(row["jig_id"], capture.jig)
    except ValueError as error:
        raise HTTPException(409, str(error)) from error
    factory = getattr(request.app.state, "camera_factory", OpenCvCamera)
    camera = factory(row["camera_index"], row["camera_serial"], row["exposure"], row["wb"], row["focus"])
    frame, reason = safe_capture(camera)
    if frame is None:
        return _manual(reason)
    observed = config_hash(camera_serial=frame.serial, exposure=frame.exposure, wb=frame.white_balance,
                           focus=frame.focus, light_id=row["light_id"], jig_ids=json.loads(row["jig_ids"]),
                           profile_version=row["profile_version"])
    with database.transaction() as conn:
        matched = verify_station(conn, plant, row["station_id"], observed, user["id"])
    if not matched:
        return _manual("Camera settings changed. Check by hand.")
    root = settings.data_dir / "images"
    reference = row["template_sha"]
    recipe = Recipe(row["id"], row["version"], row["threshold"], row["likely_threshold"], row["artifact_sha256"])
    if counts["checked"] == 0:
        if not reference or not re.fullmatch(r"[a-f0-9]{64}", reference):
            raise HTTPException(409, "This part needs a framing template.")
        path = root / "sha256" / reference[:2] / (reference + ".jpg")
        if not path.is_file() or not framing_matches(frame.jpeg, path.read_bytes()):
            raw = RawScore(None, None, Quality(False, "Framing differs from the reference. Take the photo again."),
                           recipe.model_sha256, "capture", 0, "server")
        else:
            raw, recipe = _score(request, recipe, row["view_id"], frame.jpeg)
    else:
        raw, recipe = _score(request, recipe, row["view_id"], frame.jpeg)
    tag = tag_for(raw, recipe, Part(bool(row["critical"])))
    image, _ = store_image(root, frame.jpeg)
    spot = _spot(raw.patch_map)
    with database.transaction() as conn:
        lot = get_lot(conn, plant, lot_id)
        if lot["status"] not in {"open", "reopened"} or progress(conn, lot)["next_seq"] != capture.seq:
            raise HTTPException(409, "The lot moved to another piece. Refresh before continuing.")
        previous = conn.execute(
            "SELECT retakes FROM bench_advice WHERE plant_id=? AND lot_id=? AND seq=?",
            (plant, lot_id, capture.seq),
        ).fetchone()
        retakes = (previous["retakes"] if previous else 0) + int(tag.kind == "retake")
        if retakes >= 2 and tag.kind == "retake":
            tag = tag_for(RawScore(None, None, Quality(True, "Check by hand."), "", "manual", 0, "server"),
                          recipe, Part(bool(row["critical"])))
        public = asdict(tag) | {"image": image, "reference": reference, "spot": spot}
        conn.execute(
            """INSERT INTO bench_advice (plant_id,lot_id,seq,view_id,recipe_id,recipe_version,
               created_at,tag,image_sha,reference_sha,retakes,details,engine,trust,latency_ms,score)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT (plant_id,lot_id,seq) DO UPDATE SET tag=excluded.tag,image_sha=excluded.image_sha,
               reference_sha=excluded.reference_sha,retakes=excluded.retakes,details=excluded.details,
               engine=excluded.engine,trust=excluded.trust,latency_ms=excluded.latency_ms,score=excluded.score,
               created_at=excluded.created_at,view_id=excluded.view_id,recipe_id=excluded.recipe_id,
               recipe_version=excluded.recipe_version""",
            (plant, lot_id, capture.seq, row["view_id"], recipe.id, recipe.version,
             datetime.now(timezone.utc).isoformat(), tag.kind, image, reference, retakes, json.dumps(public),
             raw.engine, raw.trust, raw.latency_ms, raw.score),
        )
        audit.record(conn, plant, user["id"], "capture_advice", "lot", lot_id,
                     {"seq": capture.seq, "kind": tag.kind, "retakes": retakes})
    return public


def _score(request, recipe, view_id, image):
    engine = request.app.state.engine
    req = ScoreRequest(recipe.id, recipe.version, view_id, image, None)
    if hasattr(engine, "score_with_recipe"):
        return engine.score_with_recipe(req, recipe)
    return engine.score(req), recipe


@router.get("/bench/lot/{lot_id}/image/{digest}")
def image(request: Request, lot_id: int, digest: str, user=Depends(INSPECTOR)):
    settings = request.app.state.settings
    if not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise HTTPException(404)
    with request.app.state.database.connection() as conn:
        allowed = conn.execute(
            """SELECT 1 FROM bench_advice WHERE plant_id=? AND lot_id=? AND (image_sha=? OR reference_sha=?)""",
            (settings.plant_id, lot_id, digest, digest),
        ).fetchone()
    path = settings.data_dir / "images" / "sha256" / digest[:2] / (digest + ".jpg")
    if not allowed or not path.is_file():
        raise HTTPException(404)
    return FileResponse(path, media_type="image/jpeg", headers={"Cache-Control": "no-store"})
