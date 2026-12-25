"""F24 — import of past trainings: `matricule;code_formation;date_debut;date_fin;heures;resultat[;organisme]`.

All or nothing, dry run first. Each (course, dates) becomes a closed historical session; passed rows grant the
course qualification. Certificates are not issued (the proofs are the original ones).
"""
from __future__ import annotations

import csv
import datetime as dt
import io
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.hr.models import Employee
from omni.core import sequences
from omni.core.models import Entity

from .. import permissions as perms
from ..models import Course, Enrollment, Session
from ..settings import setting
from .common import require
from .qualifications import grant

RESULTS = {"reussi": "passed", "réussi": "passed", "passed": "passed", "oui": "passed",
           "echoue": "failed", "échoué": "failed", "failed": "failed", "non": "failed"}


def _date(v: str) -> dt.date:
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return dt.datetime.strptime(v, fmt).date()
        except ValueError:
            pass
    raise ValueError(v)


def import_history(*, actor, entity_id: int, content: bytes, dry_run: bool = True) -> dict:
    require(actor, perms.MANAGE, entity_id)
    employees = {e.number: e for e in Employee.objects.filter(entity_id=entity_id)}
    courses = {c.code: c for c in Course.objects.filter(entity_id=entity_id)}
    rows, errors = [], []
    for i, row in enumerate(csv.reader(io.StringIO(content.decode("utf-8-sig")), delimiter=";"), start=1):
        if not row or (i == 1 and row[0].strip().lower() == "matricule"):
            continue
        row = [c.strip() for c in row] + [""] * 7
        try:
            e, c = employees.get(row[0]), courses.get(row[1].upper())
            if e is None or c is None:
                raise ValueError(_("Unknown employee number or course code."))
            start, end = _date(row[2]), _date(row[3] or row[2])
            if end < start or end > timezone.localdate():
                raise ValueError(_("Invalid dates."))
            hours = Decimal(row[4].replace(",", ".")) if row[4] else c.hours
            result = RESULTS.get(row[5].lower())
            if result is None:
                raise ValueError(_("Result must be passed or failed."))
            rows.append((e, c, start, end, hours, result))
        except (ValueError, InvalidOperation) as exc:
            errors.append({"line": i, "error": str(exc)})
    out = {"valid": len(rows), "errors": errors, "created": 0}
    if dry_run or errors:
        return out
    entity = Entity.objects.get(pk=entity_id)
    with transaction.atomic():
        sessions: dict[tuple, Session] = {}
        for e, c, start, end, hours, result in rows:
            key = (c.pk, start, end)
            if key not in sessions:
                number = sequences.next_number(name="training.session", entity=entity, on=start,
                                               pattern=setting("numbering.session_pattern", entity_id))
                sessions[key] = Session.objects.create(
                    entity_id=entity_id, number=number, course=c, starts_on=start, ends_on=end, historical=True,
                    status=Session.Status.CLOSED, closed_at=timezone.now(), capacity_max=max(1, len(rows)),
                    created_by=actor)
            en, created = Enrollment.objects.get_or_create(
                session=sessions[key], employee=e,
                defaults={"entity_id": entity_id, "status": result, "hours": hours, "attendance_rate": 100,
                          "created_by": actor})
            if created and result == "passed" and c.qualification_type_id:
                grant(actor=None, employee=e, qtype=c.qualification_type, obtained_on=end, session=sessions[key])
            out["created"] += created
    return out
