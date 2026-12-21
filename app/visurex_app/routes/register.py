"""Plant lot register, historical paper entry and export."""

from datetime import date, datetime, time, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse, Response

from .. import audit
from ..auth.routes import render
from ..auth.session import require_role
from ..exports import csv_bytes, xlsx_bytes
from .bench import get_lot, progress

router = APIRouter()
READER = require_role("lead", "owner")
LEAD = require_role("lead")
IST = timezone(timedelta(hours=5, minutes=30), "IST")


def _timezone_display(value):
    return datetime.fromisoformat(value).astimezone(IST).isoformat(timespec="minutes") if value else ""


def _day_bounds(day: str | None):
    if not day:
        return None
    try:
        return datetime.combine(date.fromisoformat(day), time.min, IST).astimezone(timezone.utc)
    except ValueError as error:
        raise HTTPException(400, "Use a valid date.") from error


def register_rows(conn, plant_id, filters):
    start = _day_bounds(filters.get("from"))
    end = _day_bounds(filters.get("to"))
    if start and end and start > end:
        raise HTTPException(400, "The start date must come before the end date.")
    filters_sql = ["lot.plant_id=?"]
    args = [plant_id]
    if start:
        filters_sql.append("lot.opened_at>=?")
        args.append(start.isoformat())
    if end:
        filters_sql.append("lot.opened_at<?")
        args.append((end + timedelta(days=1)).isoformat())
    for field, condition in (
        ("q", "instr(lower(lot.lot_no || ' ' || part.part_no || ' ' || part.name),lower(?))>0"),
        ("part", "part.part_no=?"),
        ("decision", "COALESCE(dec.outcome,lot.status)=?"),
        ("inspector", "who.id=?"),
    ):
        if filters.get(field):
            filters_sql.append(condition)
            args.append(filters[field])
    where = " AND ".join(filters_sql)
    return conn.execute(
        f"""SELECT lot.*,part.part_no,part.name,who.name AS inspector,dec.outcome,
            count(piece.id) AS checked, count(CASE WHEN piece.call='okay' THEN 1 END) AS okay,
            count(CASE WHEN piece.call='glanced' THEN 1 END) AS glanced,
            count(CASE WHEN piece.call='defect' THEN 1 END) AS defects, sum(piece.seconds)/60 AS minutes,
            count(CASE WHEN EXISTS(SELECT 1 FROM piece_tag pt WHERE pt.plant_id=piece.plant_id
                AND pt.piece_id=piece.id AND pt.tag='look_here') THEN 1 END) AS flags
            FROM lot JOIN part ON part.id=lot.part_id AND part.plant_id=lot.plant_id
            LEFT JOIN user who ON who.id=lot.inspector_id AND who.plant_id=lot.plant_id
            LEFT JOIN piece ON piece.lot_id=lot.id AND piece.plant_id=lot.plant_id AND piece.undone_reason IS NULL
            LEFT JOIN lot_decision dec ON dec.id=(SELECT max(d.id) FROM lot_decision d
                WHERE d.lot_id=lot.id AND d.plant_id=lot.plant_id)
            WHERE {where} GROUP BY lot.id ORDER BY lot.opened_at DESC,lot.id DESC""", args,
    ).fetchall()


def _export_values(row):
    return (
        _timezone_display(row["opened_at"]), row["part_no"], row["qty"], row["checked"], row["okay"],
        row["glanced"], row["flags"], row["defects"], row["outcome"] or row["status"], row["inspector"],
        row["minutes"], "", "", "Yes" if row["entered_after"] else "",
    )


@router.get("/register")
def register(request: Request, user=Depends(READER)):
    plant_id = request.app.state.settings.plant_id
    with request.app.state.database.connection() as conn:
        rows = register_rows(conn, plant_id, request.query_params)
        inspectors = conn.execute("SELECT id,name FROM user WHERE plant_id=? ORDER BY name",
                                  (plant_id,)).fetchall()
    return render(request, "plant_register.html", person=user, rows=rows, inspectors=inspectors,
                  filters=dict(request.query_params), local_date=_timezone_display)


@router.get("/register.{kind}")
def export_register(request: Request, kind: Literal["csv", "xlsx"], user=Depends(READER)):
    plant_id = request.app.state.settings.plant_id
    with request.app.state.database.connection() as conn:
        rows = register_rows(conn, plant_id, request.query_params)
    if kind == "xlsx":
        content = xlsx_bytes(map(_export_values, rows))
        media = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    else:
        content = csv_bytes(map(_export_values, rows))
        media = "text/csv"
    filename = f"lot-register-{datetime.now(IST).date().isoformat()}.{kind}"
    return Response(content, media_type=media, headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@router.get("/lot/{lot_id:int}")
def lot_record(request: Request, lot_id: int, user=Depends(READER)):
    plant_id = request.app.state.settings.plant_id
    with request.app.state.database.connection() as conn:
        lot = get_lot(conn, plant_id, lot_id)
        counts = progress(conn, lot)
        pieces = conn.execute("SELECT * FROM piece WHERE plant_id=? AND lot_id=? ORDER BY seq",
                              (plant_id, lot_id)).fetchall()
        history = conn.execute(
            """SELECT d.outcome,d.reason,u.name FROM lot_decision d JOIN user u
               ON u.id=d.decided_by AND u.plant_id=d.plant_id WHERE d.plant_id=? AND d.lot_id=? ORDER BY d.id""",
            (plant_id, lot_id),
        ).fetchall()
        events = conn.execute(
            """SELECT at,action,entity,entity_id FROM audit WHERE plant_id=?
               AND ((entity='lot' AND entity_id=?) OR (entity='piece' AND entity_id IN
               (SELECT id FROM piece WHERE plant_id=? AND lot_id=?))) ORDER BY id""",
            (plant_id, lot_id, plant_id, lot_id),
        ).fetchall()
    return render(request, "plant_lot_record.html", person=user, lot=lot, counts=counts,
                  pieces=pieces, history=history, events=events, local_date=_timezone_display)


@router.get("/lots/entered-after/new")
def paper_entry(request: Request, user=Depends(LEAD)):
    plant_id = request.app.state.settings.plant_id
    with request.app.state.database.connection() as conn:
        parts = conn.execute("SELECT id,part_no,name FROM part WHERE plant_id=? ORDER BY part_no",
                             (plant_id,)).fetchall()
        inspectors = conn.execute(
            "SELECT id,name FROM user WHERE plant_id=? AND active=1 AND role IN ('inspector','senior') ORDER BY name",
            (plant_id,),
        ).fetchall()
    return render(request, "paper_entry.html", person=user, parts=parts, inspectors=inspectors)


def _defects(source):
    labels = {}
    try:
        for line in source.splitlines():
            if not line.strip():
                continue
            name, count = line.rsplit(":", 1)
            label = name.strip()
            n = int(count)
            if not label or label in labels or n < 1:
                raise ValueError
            labels[label] = n
    except ValueError as error:
        raise HTTPException(400, "Enter each unique defect type as 'name: count'.") from error
    return labels


@router.post("/lots/entered-after/new")
def record_paper(request: Request, lot_no: str = Form(max_length=100), part_id: int = Form(),
                 qty: int = Form(gt=0, le=100_000), sampled: int = Form(gt=0, le=100_000),
                 original_time: str = Form(), inspector_id: int = Form(),
                 defect_rows: str = Form("", max_length=5000),
                 outcome: Literal["accept", "reject", "hold"] = Form(),
                 reason: str = Form(max_length=500), user=Depends(LEAD)):
    lot_no, reason = lot_no.strip(), reason.strip()
    labels = _defects(defect_rows)
    defects = sum(labels.values())
    if not lot_no or not reason or not 0 <= defects <= sampled <= qty:
        raise HTTPException(400, "Check the quantities, lot number and reason.")
    try:
        original = datetime.fromisoformat(original_time)
        if original.tzinfo is not None:
            raise ValueError
        original = original.replace(tzinfo=IST).astimezone(timezone.utc)
    except ValueError as error:
        raise HTTPException(400, "Use a valid original date and time.") from error
    plant_id = request.app.state.settings.plant_id
    with request.app.state.database.transaction() as conn:
        if not conn.execute("SELECT 1 FROM part WHERE plant_id=? AND id=?", (plant_id, part_id)).fetchone():
            raise HTTPException(404, "Part not found.")
        if not conn.execute(
            "SELECT 1 FROM user WHERE plant_id=? AND id=? AND role IN ('inspector','senior')",
            (plant_id, inspector_id),
        ).fetchone():
            raise HTTPException(404, "Inspector not found.")
        if conn.execute("SELECT 1 FROM lot WHERE plant_id=? AND lot_no=?", (plant_id, lot_no)).fetchone():
            raise HTTPException(409, "This lot number already exists.")
        lot = conn.execute(
            """INSERT INTO lot (plant_id,lot_no,part_id,qty,kind,status,entered_after,opened_at,inspector_id)
               VALUES (?,?,?,?,'incoming',?,1,?,?)""",
            (plant_id, lot_no, part_id, qty, "held" if outcome == "hold" else "decided",
             original.isoformat(), inspector_id),
        ).lastrowid
        calls = [(label, "defect") for label, count in labels.items() for _ in range(count)]
        calls.extend([(None, "okay")] * (sampled - defects))
        conn.executemany(
            "INSERT INTO piece (plant_id,lot_id,seq,call,defect_type,entered_after) VALUES (?,?,?,?,?,1)",
            ((plant_id, lot, seq, call, label) for seq, (label, call) in enumerate(calls, 1)),
        )
        conn.execute(
            """INSERT INTO lot_decision (plant_id,lot_id,outcome,reason,decided_by,lead_pin_used)
               VALUES (?,?,?,?,?,0)""", (plant_id, lot, outcome, reason, user["id"]),
        )
        audit.record(conn, plant_id, user["id"], "entered_after", "lot", lot,
                     {"reason": reason, "original_at": original.isoformat(), "sampled": sampled, "defects": defects})
    return RedirectResponse(f"/lot/{lot}", 303)


@router.post("/lot/{lot_id:int}/paper-match")
def match_paper(request: Request, lot_id: int, user=Depends(LEAD)):
    plant_id = request.app.state.settings.plant_id
    with request.app.state.database.transaction() as conn:
        lot = get_lot(conn, plant_id, lot_id)
        if not lot["paper_matched"]:
            conn.execute("UPDATE lot SET paper_matched=1 WHERE plant_id=? AND id=?", (plant_id, lot_id))
            audit.record(conn, plant_id, user["id"], "paper_match", "lot", lot_id, {})
    return RedirectResponse("/today", 303)
