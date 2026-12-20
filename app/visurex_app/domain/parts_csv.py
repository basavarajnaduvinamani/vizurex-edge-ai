"""Validate a parts list before writing any of its rows."""

import csv
import io
from dataclasses import dataclass

from .. import audit
from ..db import SQLiteDatabase

COLUMNS = ("part_no", "name", "customer", "drawing_rev", "critical", "plan", "sample_n", "accept_ac")
MAX_BYTES = 512_000


@dataclass(frozen=True)
class PartRow:
    part_no: str
    name: str
    customer: str
    drawing_rev: str
    critical: bool
    plan: str
    sample_n: int | None
    accept_ac: int | None


def parse_parts(source: str) -> tuple[list[PartRow], list[str]]:
    reader = csv.DictReader(io.StringIO(source.removeprefix("\ufeff")), strict=True)
    rows, errors = [], []
    seen = set()
    if len(source.encode("utf-8")) > MAX_BYTES:
        return rows, ["The parts list exceeds the upload limit."]
    try:
        if tuple(reader.fieldnames or ()) != COLUMNS:
            return rows, ["Use the eight columns in the parts CSV template, in the same order."]
        for row in reader:
            try:
                if None in row or None in row.values():
                    raise ValueError("each row must have eight fields")
                part_no, name, customer, drawing_rev, critical, plan, raw_n, raw_ac = (
                    row[column].strip() for column in COLUMNS
                )
                if not part_no or not name:
                    raise ValueError("part number and name are required")
                if part_no in seen:
                    raise ValueError("part number appears more than once")
                seen.add(part_no)
                if critical not in {"yes", "no"}:
                    raise ValueError("critical must be yes or no")
                if plan not in {"sample", "all"}:
                    raise ValueError("plan must be sample or all")
                n, ac = None, None
                if plan == "sample":
                    try:
                        n, ac = int(raw_n), int(raw_ac)
                    except ValueError:
                        raise ValueError("sample size and allowed defects must be whole numbers") from None
                    if not 0 <= ac < n:
                        raise ValueError("sample size must be positive and greater than allowed defects")
                elif raw_n or raw_ac:
                    raise ValueError("leave sample size and allowed defects empty when checking every piece")
                rows.append(PartRow(part_no, name, customer, drawing_rev, critical == "yes", plan, n, ac))
            except ValueError as exc:
                errors.append(f"Row {reader.line_num}: {exc}.")
    except csv.Error:
        errors.append(f"Row {reader.line_num}: the CSV could not be read.")
    if not rows and not errors:
        errors.append("Add at least one part.")
    return rows, errors


def import_parts(db: SQLiteDatabase, plant_id: str, actor_id: int,
                 source: str) -> tuple[int, list[str]]:
    rows, errors = parse_parts(source)
    if errors:
        return 0, errors
    with db.transaction() as conn:
        conn.executemany(
            """INSERT INTO part (plant_id,part_no,name,customer,drawing_rev,critical,plan_kind,sample_n,accept_ac)
               VALUES (?,?,?,?,?,?,?,?,?)
               ON CONFLICT (plant_id,part_no) DO UPDATE SET
               name=excluded.name, customer=excluded.customer, drawing_rev=excluded.drawing_rev,
               critical=excluded.critical, plan_kind=excluded.plan_kind,
               sample_n=excluded.sample_n, accept_ac=excluded.accept_ac""",
            [(plant_id, row.part_no, row.name, row.customer, row.drawing_rev, row.critical,
              row.plan, row.sample_n, row.accept_ac) for row in rows],
        )
        audit.record(conn, plant_id, actor_id, "import", "part", None, {"parts": len(rows)})
    return len(rows), []
