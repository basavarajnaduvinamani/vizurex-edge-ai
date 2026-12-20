"""Plant parts list, import, and visual checks."""

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import RedirectResponse

from .. import audit
from ..auth.routes import render
from ..auth.session import require_role
from ..domain.parts_csv import MAX_BYTES, import_parts, parse_parts

router = APIRouter()
PART_READERS = require_role("lead", "owner")
LEAD = require_role("lead")
TABS = ("Checks", "Views", "Limit samples", "Drawings", "Evidence", "Lots")


@router.get("/parts")
def parts_list(request: Request, q: str = "", user=Depends(PART_READERS)):
    plant_id = request.app.state.settings.plant_id
    with request.app.state.database.connection() as conn:
        rows = conn.execute(
            """SELECT id,part_no,name,status,status_reason FROM part
               WHERE plant_id=? AND (instr(lower(part_no),lower(?))>0 OR instr(lower(name),lower(?))>0)
               ORDER BY part_no""",
            (plant_id, q, q),
        ).fetchall()
    return render(request, "parts.html", person=user, rows=rows, query=q)


@router.get("/parts/import")
def import_page(request: Request, user=Depends(LEAD)):
    return render(request, "parts_import.html", person=user)


@router.post("/parts/import")
async def preview(request: Request, file: UploadFile = File(), user=Depends(LEAD)):
    raw = await file.read(MAX_BYTES + 1)
    source = ""
    if len(raw) > MAX_BYTES:
        rows, errors = [], ["The parts list exceeds the upload limit."]
    else:
        try:
            source = raw.decode("utf-8-sig")
            rows, errors = parse_parts(source)
        except UnicodeDecodeError:
            rows, errors = [], ["Save the spreadsheet as UTF-8 CSV and upload it again."]
    return render(request, "parts_import.html", person=user, rows=rows[:10], count=len(rows),
                  errors=errors, source=source if not errors else "")


@router.post("/parts/import/confirm")
def confirm(request: Request, source: str = Form(), user=Depends(LEAD)):
    count, errors = import_parts(request.app.state.database, request.app.state.settings.plant_id,
                                 user["id"], source)
    if errors:
        response = render(request, "parts_import.html", person=user, errors=errors)
        response.status_code = 400
        return response
    return RedirectResponse(f"/parts?imported={count}", 303)


@router.get("/parts/{part_id:int}")
def part_detail(request: Request, part_id: int, tab: str = "Checks", user=Depends(PART_READERS)):
    plant_id = request.app.state.settings.plant_id
    if tab not in TABS:
        raise HTTPException(404, "Unknown section.")
    with request.app.state.database.connection() as conn:
        part = conn.execute("SELECT * FROM part WHERE plant_id=? AND id=?", (plant_id, part_id)).fetchone()
        if part is None:
            raise HTTPException(404, "Part not found.")
        checks = conn.execute("SELECT * FROM part_check WHERE plant_id=? AND part_id=? ORDER BY id",
                              (plant_id, part_id)).fetchall()
    return render(request, "part_detail.html", person=user, part=part, checks=checks, tabs=TABS, tab=tab)


@router.post("/parts/{part_id:int}/checks")
@router.post("/parts/{part_id:int}/checks/{check_id:int}")
def save_check(request: Request, part_id: int, check_id: int | None = None, name: str = Form(),
               method: str = Form(), defect_type: str = Form(""), critical: bool = Form(False),
               user=Depends(LEAD)):
    plant_id = request.app.state.settings.plant_id
    if not name.strip() or method not in {"camera", "eye", "gauge"}:
        raise HTTPException(400, "Add a check name and choose a method.")
    with request.app.state.database.transaction() as conn:
        if not conn.execute("SELECT 1 FROM part WHERE plant_id=? AND id=?", (plant_id, part_id)).fetchone():
            raise HTTPException(404, "Part not found.")
        values = (name.strip(), defect_type.strip(), method, critical, plant_id, part_id)
        if check_id is None:
            cursor = conn.execute(
                "INSERT INTO part_check (name,defect_type,method,critical,plant_id,part_id) VALUES (?,?,?,?,?,?)",
                values,
            )
            audit.record(conn, plant_id, user["id"], "add", "part_check", cursor.lastrowid, {"part_id": part_id})
        else:
            cursor = conn.execute(
                "UPDATE part_check SET name=?,defect_type=?,method=?,critical=? WHERE plant_id=? AND part_id=? AND id=?",
                (*values, check_id),
            )
            if not cursor.rowcount:
                raise HTTPException(404, "Check not found.")
            audit.record(conn, plant_id, user["id"], "edit", "part_check", check_id, {"part_id": part_id})
    return RedirectResponse(f"/parts/{part_id}", 303)
