"""Plant backup status and completed restore drill record."""

import json
import os
from pathlib import Path

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse

from .. import audit
from ..auth.routes import render
from ..auth.session import require_role

router = APIRouter()
ADMIN = require_role("setup", "lead")


@router.get("/station/backups")
def status(request: Request, user=Depends(ADMIN)):
    settings = request.app.state.settings
    location = Path(os.environ.get("VISUREX_BACKUP_DIR", str(settings.data_dir / "backups")))
    path = location / "manifest.json"
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        manifest = None
    except (OSError, json.JSONDecodeError):
        manifest = {"warning": "The backup manifest could not be opened."}
    with request.app.state.database.connection() as conn:
        drill = conn.execute(
            """SELECT max(at) FROM audit WHERE plant_id=? AND action='restore_drill' AND entity='database'""",
            (settings.plant_id,),
        ).fetchone()[0]
    return render(request, "backups.html", person=user, manifest=manifest, drill=drill)


@router.post("/station/backups/drill")
def record_drill(request: Request, user=Depends(ADMIN)):
    with request.app.state.database.transaction() as conn:
        audit.record(conn, request.app.state.settings.plant_id, user["id"], "restore_drill", "database", None, {})
    return RedirectResponse("/station/backups", 303)
