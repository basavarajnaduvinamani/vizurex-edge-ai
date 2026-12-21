"""Persistent manual bench and append-only piece history."""

import json
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from .. import audit
from ..auth.routes import render
from ..auth.session import require_role
from ..domain.plan import allowance, sample_size

router = APIRouter()
INSPECTOR = require_role("inspector", "senior")


class PieceInput(BaseModel):
    seq: int = Field(gt=0)
    call: Literal["okay", "glanced", "defect", "unsure"]
    defect_type: str = Field(default="", max_length=150)
    seconds: float = Field(ge=0, allow_inf_nan=False)
    flag_override: bool = False


class UndoInput(BaseModel):
    reason: str = Field(min_length=1, max_length=250)


def get_lot(conn, plant_id: str, lot_id: int):
    lot = conn.execute(
        """SELECT lot.*,part.name,part.part_no,part.plan_kind,part.sample_n,part.accept_ac
           FROM lot JOIN part ON part.plant_id=lot.plant_id AND part.id=lot.part_id
           WHERE lot.plant_id=? AND lot.id=?""", (plant_id, lot_id)
    ).fetchone()
    if lot is None:
        raise HTTPException(404, "Lot not found.")
    return lot


def progress(conn, lot):
    row = conn.execute(
        """SELECT COALESCE(MAX(seq),0)+1 AS next_seq,
           COUNT(CASE WHEN undone_reason IS NULL THEN 1 END) AS checked,
           COUNT(CASE WHEN undone_reason IS NULL AND call='defect' THEN 1 END) AS defects,
           COUNT(CASE WHEN undone_reason IS NULL AND call='unsure' THEN 1 END) AS waiting
           FROM piece WHERE plant_id=? AND lot_id=?""", (lot["plant_id"], lot["id"])
    ).fetchone()
    return dict(row) | {
        "target": sample_size(lot, lot["qty"]),
        "allowed": allowance(lot, lot["qty"]),
    }


def _label_options(conn, lot):
    return conn.execute(
        "SELECT label,icon_key FROM defect_type WHERE plant_id=? AND part_id=? ORDER BY label",
        (lot["plant_id"], lot["part_id"]),
    ).fetchall()


@router.get("/bench")
def choose_lot(request: Request, lot_no: str = "", user=Depends(INSPECTOR)):
    plant_id = request.app.state.settings.plant_id
    with request.app.state.database.connection() as conn:
        existing = conn.execute("SELECT id FROM lot WHERE plant_id=? AND lot_no=?",
                                (plant_id, lot_no.strip())).fetchone()
        if existing:
            return RedirectResponse(f"/bench/lot/{existing['id']}", 303)
        parts = conn.execute("SELECT id,part_no,name FROM part WHERE plant_id=? ORDER BY part_no",
                             (plant_id,)).fetchall()
    return render(request, "bench_choose.html", person=user, lot_no=lot_no, parts=parts)


@router.post("/bench")
def open_lot(request: Request, lot_no: str = Form(min_length=1, max_length=100),
             part_id: int = Form(), qty: int = Form(gt=0), supplier: str = Form(""),
             kind: Literal["incoming", "production", "reinspection"] = Form(),
             user=Depends(INSPECTOR)):
    plant_id = request.app.state.settings.plant_id
    lot_no = lot_no.strip()
    if not lot_no:
        raise HTTPException(400, "Enter the lot card number.")
    with request.app.state.database.transaction() as conn:
        existing = conn.execute("SELECT id FROM lot WHERE plant_id=? AND lot_no=?",
                                (plant_id, lot_no)).fetchone()
        if existing:
            return RedirectResponse(f"/bench/lot/{existing['id']}", 303)
        part = conn.execute("SELECT * FROM part WHERE plant_id=? AND id=?", (plant_id, part_id)).fetchone()
        if part is None:
            raise HTTPException(404, "Part not found.")
        cursor = conn.execute(
            """INSERT INTO lot (plant_id,lot_no,part_id,qty,supplier,kind,opened_at,inspector_id)
               VALUES (?,?,?,?,?,?,?,?)""",
            (plant_id, lot_no, part_id, qty, supplier.strip(), kind,
             datetime.now(timezone.utc).isoformat(), user["id"]),
        )
        lot_id = cursor.lastrowid
        conn.execute(
            """INSERT OR IGNORE INTO defect_type (plant_id,part_id,label,icon_key)
               SELECT plant_id,part_id,trim(defect_type),'spot' FROM part_check
               WHERE plant_id=? AND part_id=? AND trim(defect_type)<>''""",
            (plant_id, part_id),
        )
        audit.record(conn, plant_id, user["id"], "open", "lot", lot_id, {"lot_no": lot_no})
    return RedirectResponse(f"/bench/lot/{lot_id}", 303)


@router.get("/bench/lot/{lot_id}")
def lot_bench(request: Request, lot_id: int, user=Depends(INSPECTOR)):
    plant_id = request.app.state.settings.plant_id
    with request.app.state.database.connection() as conn:
        lot = get_lot(conn, plant_id, lot_id)
        counts = progress(conn, lot)
        labels = _label_options(conn, lot)
        pending = conn.execute(
            "SELECT details FROM bench_advice WHERE plant_id=? AND lot_id=? AND seq=?",
            (plant_id, lot_id, counts["next_seq"]),
        ).fetchone()
        camera_enabled = conn.execute(
            """SELECT 1 FROM part p JOIN part_check c ON c.part_id=p.id AND c.plant_id=p.plant_id
               JOIN view v ON v.part_check_id=c.id AND v.plant_id=c.plant_id
               JOIN recipe r ON r.view_id=v.id AND r.plant_id=v.plant_id
               WHERE p.plant_id=? AND p.id=? AND p.status='assisting' AND r.approved_at IS NOT NULL LIMIT 1""",
            (plant_id, lot["part_id"]),
        ).fetchone()
    request.session["lot_id"] = lot_id
    return render(request, "bench_lot.html", person=user, lot=lot, counts=counts, labels=labels,
                  manual_reason=request.session.get("manual_reason", ""), camera_enabled=bool(camera_enabled),
                  advice=json.loads(pending["details"]) if pending else None)


@router.post("/bench/lot/{lot_id}/piece", include_in_schema=False)
@router.post("/api/lot/{lot_id}/piece")
def record_piece(request: Request, lot_id: int, piece: PieceInput, user=Depends(INSPECTOR)):
    plant_id = request.app.state.settings.plant_id
    with request.app.state.database.transaction() as conn:
        lot = get_lot(conn, plant_id, lot_id)
        if lot["status"] not in ("open", "reopened"):
            raise HTTPException(409, "This lot is read-only.")
        counts = progress(conn, lot)
        previous = conn.execute(
            "SELECT call,defect_type,undone_reason FROM piece WHERE plant_id=? AND lot_id=? AND seq=?",
            (plant_id, lot_id, piece.seq),
        ).fetchone()
        label = piece.defect_type.strip() if piece.call == "defect" else None
        if previous:
            if previous["undone_reason"] is None and (previous["call"], previous["defect_type"]) == (piece.call, label):
                return counts
            raise HTTPException(409, "This piece changed. Refresh the lot.")
        if piece.seq != counts["next_seq"] or counts["checked"] >= counts["target"]:
            raise HTTPException(409, "This lot moved to a different piece. Refresh the lot.")
        advice = conn.execute(
            "SELECT * FROM bench_advice WHERE plant_id=? AND lot_id=? AND seq=?",
            (plant_id, lot_id, piece.seq),
        ).fetchone()
        view = json.loads(advice["details"]) if advice else {}
        if view.get("kind") == "retake":
            raise HTTPException(409, "Take the photo again.")
        if piece.call == "glanced" and not view.get("pass_cue"):
            raise HTTPException(409, "Check the circled spot first." if view.get("kind") == "look_here"
                                else "Record your inspection first.")
        if view.get("kind") == "look_here" and piece.call == "okay" and not piece.flag_override:
            raise HTTPException(409, "Confirm the flag override.")
        if piece.call == "defect" and label not in {"Other", *(row["label"] for row in _label_options(conn, lot))}:
            raise HTTPException(400, "Choose a defect type.")
        cursor = conn.execute(
            """INSERT INTO piece (plant_id,lot_id,seq,call,defect_type,seconds)
               VALUES (?,?,?,?,?,?)""", (plant_id, lot_id, piece.seq, piece.call, label, piece.seconds),
        )
        piece_id = cursor.lastrowid
        if advice:
            conn.execute(
                "INSERT INTO capture (plant_id,piece_id,view_id,image_sha256,captured_at) VALUES (?,?,?,?,?)",
                (plant_id, piece_id, advice["view_id"], advice["image_sha"], advice["created_at"]),
            )
            conn.execute(
                """INSERT INTO piece_tag (plant_id,piece_id,view_id,tag,hidden,recipe_id,recipe_version,
                   engine,trust,latency_ms,score) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                (plant_id, piece_id, advice["view_id"], advice["tag"], bool(view.get("hidden")), advice["recipe_id"],
                 advice["recipe_version"], advice["engine"], advice["trust"], advice["latency_ms"], advice["score"]),
            )
        audit.record(conn, plant_id, user["id"], "record", "piece", piece_id,
                     {"call": piece.call, "flag_override": bool(piece.flag_override and view.get("kind") == "look_here")})
        return progress(conn, lot)


@router.post("/bench/lot/{lot_id}/undo", include_in_schema=False)
@router.post("/api/lot/{lot_id}/undo")
def undo_piece(request: Request, lot_id: int, undo: UndoInput, user=Depends(INSPECTOR)):
    plant_id = request.app.state.settings.plant_id
    reason = undo.reason.strip()
    if not reason:
        raise HTTPException(400, "Enter the undo reason.")
    with request.app.state.database.transaction() as conn:
        lot = get_lot(conn, plant_id, lot_id)
        if lot["status"] not in ("open", "reopened"):
            raise HTTPException(409, "This lot is read-only.")
        latest = conn.execute(
            """SELECT id FROM piece WHERE plant_id=? AND lot_id=? AND undone_reason IS NULL
               ORDER BY seq DESC LIMIT 1""", (plant_id, lot_id)
        ).fetchone()
        if latest is None:
            raise HTTPException(409, "No recorded piece to undo.")
        conn.execute("UPDATE piece SET undone_reason=? WHERE id=?", (reason, latest["id"]))
        audit.record(conn, plant_id, user["id"], "undo", "piece", latest["id"], {"reason": reason})
        return progress(conn, lot)
