"""F20 — interoperability: iCalendar (RFC 5545) of approved absences and holidays; CSV import of punches
(`matricule;date-heure;sens`) with a simulation mode and a per-line error report."""
from __future__ import annotations

import csv
import datetime as dt
import io
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from modules.hr.models import Employee

from .models import Punch
from .services.leave import can_read_reason
from .services.punch import punch

MAX_LINES = 5000


def _esc(text: str) -> str:
    return text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _event(uid: str, start: dt.date, end: dt.date, summary: str, stamp: str) -> list[str]:
    return ["BEGIN:VEVENT", f"UID:{uid}", f"DTSTAMP:{stamp}", f"DTSTART;VALUE=DATE:{start:%Y%m%d}",
            f"DTEND;VALUE=DATE:{end + dt.timedelta(days=1):%Y%m%d}", f"SUMMARY:{_esc(summary)}",
            "TRANSP:TRANSPARENT", "END:VEVENT"]


def to_ics(requests, holidays, user) -> str:
    """Confidential types are exported as « Absent » unless the reader may see them (RG21)."""
    stamp = timezone.now().strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Omni//attendance//FR", "CALSCALE:GREGORIAN"]
    for r in requests:
        label = r.absence_type.name if can_read_reason(user, r) else "Absent"
        lines += _event(f"leave-{r.pk}@omni", r.starts_on, r.ends_on, f"{r.employee.full_name} — {label}", stamp)
    for h in holidays:
        lines += _event(f"holiday-{h.pk}@omni", h.date, h.date, h.name, stamp)
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


DIRECTIONS = {"in": "in", "e": "in", "entree": "in", "entrée": "in", "out": "out", "s": "out", "sortie": "out"}


def _parse_at(value: str) -> dt.datetime:
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%d/%m/%Y %H:%M"):
        try:
            return timezone.make_aware(dt.datetime.strptime(value.strip(), fmt))
        except ValueError:
            continue
    raise ValueError(value)


@transaction.atomic
def import_punches(*, actor, entity_id: int, content: str, dry_run: bool = False) -> dict:
    """Each line is checked like a manual punch (rights, SoD1, contract, open period). With `dry_run` nothing
    is written. Returns counters and errors per line."""
    sample = content[:2048]
    delimiter = ";" if sample.count(";") >= sample.count(",") else ","
    rows = list(csv.reader(io.StringIO(content), delimiter=delimiter))
    if rows and rows[0] and not any(ch.isdigit() for ch in rows[0][1] if len(rows[0]) > 1):
        rows = rows[1:]                                                # header line
    if len(rows) > MAX_LINES:
        raise ValidationError({"file": [f"At most {MAX_LINES} lines per file."]})
    numbers = {r[0].strip() for r in rows if r}
    employees = {e.number: e for e in Employee.objects.filter(entity_id=entity_id, number__in=numbers)}
    created, ignored, errors = 0, 0, []
    for i, row in enumerate(rows, start=1):
        try:
            if len(row) < 3:
                raise ValueError("expected 3 columns: matricule;date-heure;sens")
            e = employees.get(row[0].strip())
            if e is None:
                raise ValueError(f"unknown employee number {row[0].strip()}")
            direction = DIRECTIONS.get(row[2].strip().lower())
            if direction is None:
                raise ValueError(f"unknown direction {row[2].strip()}")
            with transaction.atomic():
                p = punch(actor=actor, employee=e, at=_parse_at(row[1]), direction=direction,
                          source=Punch.Source.IMPORT, note="import")
            if p is None:
                ignored += 1
            else:
                created += 1
        except ValidationError as exc:
            errors.append({"line": i, "error": " ".join(exc.messages)})
        except Exception as exc:  # noqa: BLE001 — reported per line, the other lines go on
            errors.append({"line": i, "error": str(exc)})
    if dry_run:
        transaction.set_rollback(True)
    return {"dry_run": dry_run, "lines": len(rows), "created": created, "ignored": ignored, "errors": errors}


@transaction.atomic
def import_balances(*, actor, entity_id: int, content: str, dry_run: bool = False) -> dict:
    """F08 / F20 — opening balances `matricule;code_type;jours[;date]` (initial movement, reason « reprise »).
    Each line goes through `balance.adjust`: rights, balance type and SoD3 (beyond P13 days the line waits for
    a second person and is counted in `pending`)."""
    from .models import AbsenceType
    from .services.balance import adjust

    sample = content[:2048]
    delimiter = ";" if sample.count(";") >= sample.count(",") else ","
    rows = [r for r in csv.reader(io.StringIO(content), delimiter=delimiter) if any(c.strip() for c in r)]
    if rows and len(rows[0]) > 2 and not _is_number(rows[0][2]):
        rows = rows[1:]                                                # header line
    if len(rows) > MAX_LINES:
        raise ValidationError({"file": [f"At most {MAX_LINES} lines per file."]})
    employees = {e.number: e for e in Employee.objects.filter(entity_id=entity_id,
                                                              number__in={r[0].strip() for r in rows})}
    types = {t.code: t for t in AbsenceType.objects.filter(entity_id=entity_id, deducts_balance=True)}
    created, pending, errors = 0, 0, []
    for i, row in enumerate(rows, start=1):
        try:
            if len(row) < 3:
                raise ValueError("expected matricule;code_type;jours[;date]")
            e = employees.get(row[0].strip())
            if e is None:
                raise ValueError(f"unknown employee number {row[0].strip()}")
            t = types.get(row[1].strip().upper())
            if t is None:
                raise ValueError(f"unknown absence type with a balance: {row[1].strip()}")
            days = Decimal(row[2].strip().replace(",", "."))
            on = dt.date.fromisoformat(row[3].strip()) if len(row) > 3 and row[3].strip() else None
            with transaction.atomic():
                mv = adjust(actor=actor, employee=e, absence_type=t, days=days, reason="reprise", on=on,
                            kind="initial")
            created += 1
            pending += int(not mv.approved)
        except ValidationError as exc:
            errors.append({"line": i, "error": " ".join(exc.messages)})
        except (ValueError, ArithmeticError) as exc:
            errors.append({"line": i, "error": str(exc)})
    if dry_run:
        transaction.set_rollback(True)
    return {"dry_run": dry_run, "lines": len(rows), "created": created, "pending": pending, "errors": errors}


def _is_number(value: str) -> bool:
    try:
        Decimal(value.strip().replace(",", "."))
        return True
    except ArithmeticError:
        return False
