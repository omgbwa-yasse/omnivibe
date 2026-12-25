"""F14 / F15 — iCalendar (RFC 5545) of published shifts, CSV export, CSV import of shifts with simulation."""
from __future__ import annotations

import csv
import datetime as dt
import io

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from modules.hr.models import Employee

from .models import Roster, ShiftType, WorkPost
from .services.roster import add_shift

MAX_LINES = 10000


def _esc(text: str) -> str:
    return text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def to_ics(shifts, title: str) -> str:
    stamp = timezone.now().strftime("%Y%m%dT%H%M%SZ")
    utc = dt.UTC
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Omni//shifts//FR", "CALSCALE:GREGORIAN",
             f"X-WR-CALNAME:{_esc(title)}"]
    for s in shifts:
        label = s.shift_type.name if s.shift_type else "Quart"
        if s.post:
            label += f" — {s.post.name}"
        lines += ["BEGIN:VEVENT", f"UID:shift-{s.pk}@omni", f"DTSTAMP:{stamp}",
                  f"DTSTART:{s.starts_at.astimezone(utc):%Y%m%dT%H%M%SZ}",
                  f"DTEND:{s.ends_at.astimezone(utc):%Y%m%dT%H%M%SZ}", f"SUMMARY:{_esc(label)}", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def to_csv(shifts) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["matricule", "employe", "date", "debut", "fin", "pause_min", "quart", "poste", "type", "statut"])
    for s in shifts:
        w.writerow([s.employee.number, s.employee.full_name, s.date, f"{timezone.localtime(s.starts_at):%H:%M}",
                    f"{timezone.localtime(s.ends_at):%H:%M}", s.break_minutes,
                    s.shift_type.code if s.shift_type else "", s.post.code if s.post else "", s.kind, s.status])
    return buf.getvalue()


@transaction.atomic
def import_shifts(*, actor, roster: Roster, content: str, dry_run: bool = False) -> dict:
    """`matricule;date;code_quart[;code_poste]` — each line goes through `add_shift` (rights, scope, rules)."""
    sample = content[:2048]
    delimiter = ";" if sample.count(";") >= sample.count(",") else ","
    rows = [r for r in csv.reader(io.StringIO(content), delimiter=delimiter) if any(c.strip() for c in r)]
    if rows and len(rows[0]) > 1 and not rows[0][1].strip()[:1].isdigit():
        rows = rows[1:]
    if len(rows) > MAX_LINES:
        raise ValidationError({"file": [f"At most {MAX_LINES} lines per file."]})
    employees = {e.number: e for e in Employee.objects.filter(entity_id=roster.entity_id,
                                                              number__in={r[0].strip() for r in rows})}
    types = {t.code: t for t in ShiftType.objects.filter(entity_id=roster.entity_id, is_active=True)}
    posts = {p.code: p for p in WorkPost.objects.filter(entity_id=roster.entity_id, unit_id=roster.unit_id)}
    created, warnings, errors = 0, 0, []
    for i, row in enumerate(rows, start=1):
        try:
            if len(row) < 3:
                raise ValueError("expected matricule;date;code_quart[;code_poste]")
            e = employees.get(row[0].strip())
            if e is None:
                raise ValueError(f"unknown employee number {row[0].strip()}")
            t = types.get(row[2].strip().upper())
            if t is None:
                raise ValueError(f"unknown shift type {row[2].strip()}")
            post = None
            if len(row) > 3 and row[3].strip():
                post = posts.get(row[3].strip().upper())
                if post is None:
                    raise ValueError(f"unknown post {row[3].strip()}")
            with transaction.atomic():
                _s, w = add_shift(actor=actor, roster=roster, employee=e, date=dt.date.fromisoformat(row[1].strip()),
                                  shift_type=t, post=post)
            created += 1
            warnings += len(w)
        except ValidationError as exc:
            errors.append({"line": i, "error": " ".join(exc.messages)})
        except ValueError as exc:
            errors.append({"line": i, "error": str(exc)})
    if dry_run:
        transaction.set_rollback(True)
    return {"dry_run": dry_run, "lines": len(rows), "created": created, "warnings": warnings, "errors": errors}
