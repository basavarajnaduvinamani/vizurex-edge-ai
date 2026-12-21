"""Human lot decisions and the lead's waiting tray."""

from typing import Literal

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse

from .. import audit
from ..auth.routes import render
from ..auth.session import require_lead_pin, require_role
from ..domain.lot_rule import lot_outcome
from ..domain.pending import pending_items, pending_message
from .bench import get_lot, progress

router = APIRouter()
READER = require_role("inspector", "senior", "lead")
INSPECTOR = require_role("inspector", "senior")
LEAD = require_role("lead")


def _data(request, lot_id):
    database = request.app.state.database
    plant = request.app.state.settings.plant_id
    with database.connection() as conn:
        lot = get_lot(conn, plant, lot_id)
        counts = progress(conn, lot)
        pending = pending_items(conn, lot)
        last = conn.execute(
            """SELECT lot_decision.*, user.name FROM lot_decision
               JOIN user ON user.id=lot_decision.decided_by AND user.plant_id=lot_decision.plant_id
               WHERE lot_decision.plant_id=? AND lot_id=? ORDER BY lot_decision.id DESC LIMIT 1""",
            (plant, lot_id),
        ).fetchone()
    outcome, summary = lot_outcome(counts["defects"], counts["allowed"])
    return {"lot": lot, "counts": counts, "pending": pending, "last": last,
            "outcome": outcome, "summary": summary, "pending_text": pending_message(len(pending))}


def _complete(conn, lot):
    waiting = pending_items(conn, lot)
    if waiting:
        if any(item["kind"] == "flag" for item in waiting):
            raise HTTPException(409, "Confirm each flagged piece before deciding.")
        raise HTTPException(409, pending_message(len(waiting)))
    counts = progress(conn, lot)
    if counts["checked"] < counts["target"]:
        raise HTTPException(409, "Finish checking the sample before deciding.")
    return counts


def _record(conn, lot, user, outcome, reason, *, lead_pin=False):
    cursor = conn.execute(
        """INSERT INTO lot_decision (plant_id,lot_id,outcome,reason,decided_by,lead_pin_used)
           VALUES (?,?,?,?,?,?)""",
        (lot["plant_id"], lot["id"], outcome, reason, user["id"], lead_pin),
    )
    status = {"accept": "decided", "hold": "held", "reject": "decided", "reopen": "reopened"}[outcome]
    conn.execute("UPDATE lot SET status=? WHERE plant_id=? AND id=?", (status, lot["plant_id"], lot["id"]))
    audit.record(conn, lot["plant_id"], user["id"], outcome, "lot", lot["id"],
                 {"decision_id": cursor.lastrowid, "reason": reason, "lead_pin_used": lead_pin})


@router.get("/lot/{lot_id}/decision")
def decision(request: Request, lot_id: int, user=Depends(READER)):
    return render(request, "lot_decision.html", person=user, **_data(request, lot_id))


@router.post("/lot/{lot_id}/decision")
def inspector_decision(request: Request, lot_id: int, action: Literal["accept", "request-hold"] = Form(),
                       user=Depends(INSPECTOR)):
    plant_id = request.app.state.settings.plant_id
    with request.app.state.database.transaction() as conn:
        lot = get_lot(conn, plant_id, lot_id)
        if lot["status"] not in ("open", "reopened"):
            raise HTTPException(409, "This lot is read-only.")
        if action == "accept":
            counts = _complete(conn, lot)
            if lot_outcome(counts["defects"], counts["allowed"])[0] != "within_plan":
                raise HTTPException(409, "The plan says to sort this lot.")
            _record(conn, lot, user, "accept", "Within plan")
        else:
            waiting = pending_items(conn, lot)
            counts = progress(conn, lot)
            if not waiting:
                counts = _complete(conn, lot)
                if lot_outcome(counts["defects"], counts["allowed"])[0] != "sort_required":
                    raise HTTPException(409, "This lot is within plan.")
            conn.execute("UPDATE lot SET status='held' WHERE plant_id=? AND id=?", (plant_id, lot_id))
            audit.record(conn, plant_id, user["id"], "request_hold", "lot", lot_id,
                         {"reason": "Waiting tray" if waiting else "Plan requires sorting"})
    return RedirectResponse(f"/lot/{lot_id}/decision", 303)


@router.get("/lot/{lot_id}/lead")
def lead_form(request: Request, lot_id: int, user=Depends(LEAD)):
    return render(request, "lot_lead.html", person=user, **_data(request, lot_id))


@router.post("/lot/{lot_id}/lead")
def lead_decision(request: Request, lot_id: int,
                  action: Literal["reject", "hold", "reopen"] = Form(),
                  reason: str = Form(max_length=500), pin: str = Form()):
    user = require_lead_pin(request, pin)
    reason = reason.strip()
    if not reason:
        raise HTTPException(400, "Enter a reason for the decision.")
    plant_id = request.app.state.settings.plant_id
    with request.app.state.database.transaction() as conn:
        lot = get_lot(conn, plant_id, lot_id)
        if action == "reopen":
            if lot["status"] not in ("held", "decided"):
                raise HTTPException(409, "Only a held or decided lot can be reopened.")
        elif lot["status"] not in ("open", "held", "reopened"):
            raise HTTPException(409, "Re-open this lot before changing its decision.")
        elif action == "reject":
            _complete(conn, lot)
            reason = f"{reason} (sort on paper)"
        _record(conn, lot, user, action, reason, lead_pin=True)
    return RedirectResponse(f"/lot/{lot_id}/decision", 303)


@router.get("/lot/{lot_id}/tray")
def tray(request: Request, lot_id: int, user=Depends(LEAD)):
    return render(request, "lot_tray.html", person=user, **_data(request, lot_id))


@router.post("/lot/{lot_id}/tray/{piece_id}")
def settle_piece(request: Request, lot_id: int, piece_id: int,
                 call: Literal["okay", "defect"] = Form(), user=Depends(LEAD)):
    plant_id = request.app.state.settings.plant_id
    with request.app.state.database.transaction() as conn:
        lot = get_lot(conn, plant_id, lot_id)
        if lot["status"] == "decided":
            raise HTTPException(409, "Re-open this lot before changing its decision.")
        cursor = conn.execute(
            """UPDATE piece SET call=? WHERE plant_id=? AND lot_id=? AND id=? AND call='unsure'
               AND undone_reason IS NULL""", (call, plant_id, lot_id, piece_id),
        )
        if not cursor.rowcount:
            raise HTTPException(409, "This piece is no longer waiting.")
        audit.record(conn, plant_id, user["id"], "settle", "piece", piece_id,
                     {"previous": "unsure", "call": call, "lot_id": lot_id})
    return RedirectResponse(f"/lot/{lot_id}/tray", 303)
