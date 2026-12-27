"""Spreadsheet exports using CSV and openpyxl as specified by T-08."""

import csv
from io import BytesIO, StringIO

from openpyxl import Workbook

REGISTER_COLUMNS = (
    "Date", "Part", "Qty", "Sampled", "Okay", "Glanced: no issue", "Flags", "Confirmed defects",
    "Decision", "Inspector", "Minutes", "NCR", "Recipe@version", "Entered after",
)


def _cell(value):
    if isinstance(value, str) and value.lstrip()[:1] in {"=", "+", "-", "@"}:
        return "'" + value
    return value


def csv_table(columns, rows, preamble=()):
    """CSV with a header row (UTF-8 with BOM for Excel); cells that a spreadsheet would run as a formula are
    quoted. preamble: rows written before the header (e.g. a stamp line)."""
    stream = StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerows(tuple(map(_cell, row)) for row in preamble)
    writer.writerow(columns)
    writer.writerows(tuple(map(_cell, row)) for row in rows)
    return stream.getvalue().encode("utf-8-sig")


def csv_bytes(rows):
    return csv_table(REGISTER_COLUMNS, rows)


def xlsx_bytes(rows):
    workbook = Workbook(write_only=True)
    sheet = workbook.create_sheet("Lots")
    sheet.append(REGISTER_COLUMNS)
    for row in rows:
        sheet.append(tuple(map(_cell, row)))
    stream = BytesIO()
    workbook.save(stream)
    return stream.getvalue()
