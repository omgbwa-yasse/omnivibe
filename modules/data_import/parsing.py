"""Read an uploaded CSV or Excel (.xlsx) file into header + rows of text cells."""
from __future__ import annotations

import csv
import datetime as dt
import io

from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _

MAX_BYTES = 5 * 1024 * 1024
MAX_ROWS = 5000


def _cell(value) -> str:
    if value is None:
        return ""
    if isinstance(value, dt.datetime):
        return value.date().isoformat() if value.time() == dt.time() else value.isoformat(sep=" ")
    if isinstance(value, dt.date):
        return value.isoformat()
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def _csv(raw: bytes) -> list[list[str]]:
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=";,\t")
        delimiter = dialect.delimiter
    except csv.Error:
        delimiter = ";" if sample.count(";") > sample.count(",") else ","
    return [[c.strip() for c in row] for row in csv.reader(io.StringIO(text), delimiter=delimiter)]


def _xlsx(raw: bytes) -> list[list[str]]:
    from openpyxl import load_workbook
    try:
        wb = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    except Exception as exc:  # noqa: BLE001 — corrupt or not an Excel file
        raise ValidationError({"file": [_("This Excel file cannot be read.")]}) from exc
    sheet = wb.worksheets[0]
    rows = [[_cell(v) for v in row] for row in sheet.iter_rows(values_only=True, max_row=MAX_ROWS + 2)]
    wb.close()
    return rows


def read_table(name: str, raw: bytes) -> tuple[list[str], list[list[str]]]:
    if len(raw) > MAX_BYTES:
        raise ValidationError({"file": [_("The file is larger than 5 MB.")]})
    lower = name.lower()
    if lower.endswith(".xlsx"):
        if not raw.startswith(b"PK"):
            raise ValidationError({"file": [_("This Excel file cannot be read.")]})
        rows = _xlsx(raw)
    elif lower.endswith((".csv", ".txt")):
        if b"\x00" in raw[:2048]:
            raise ValidationError({"file": [_("This file is not a text CSV file.")]})
        rows = _csv(raw)
    else:
        raise ValidationError({"file": [_("Choose a CSV or Excel (.xlsx) file.")]})
    rows = [r for r in rows if any(c for c in r)]
    if len(rows) < 2:
        raise ValidationError({"file": [_("The file needs a header line and at least one data line.")]})
    if len(rows) - 1 > MAX_ROWS:
        raise ValidationError({"file": [_("%(max)s lines at most per import.") % {"max": MAX_ROWS}]})
    headers = [h or f"#{i + 1}" for i, h in enumerate(rows[0])]
    width = len(headers)
    body = [(r + [""] * width)[:width] for r in rows[1:]]
    return headers, body
