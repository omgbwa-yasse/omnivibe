"""F18 / pattern T9 — exports: CSV and HR Open Standards JSON (Person, Employment).

Sensitive fields are exported only when `with_sensitive` (the caller checked hr.view_sensitive).
"""
from __future__ import annotations

import csv
import io

from django.db.models import QuerySet

from .models import Employee
from .selectors import contract_in_force

LIST_COLUMNS = ["number", "last_name", "first_names", "sex", "birth_date", "nationality", "status", "unit", "job",
                "hired_on", "left_on", "work_email", "phone"]
SENSITIVE_COLUMNS = ["social_security_number", "id_number", "bank_name", "bank_account"]


def _value(e: Employee, col: str) -> str:
    if col == "unit":
        return e.unit.name if e.unit else ""
    if col == "job":
        return e.job.name if e.job else ""
    v = getattr(e, col)
    return v.isoformat() if hasattr(v, "isoformat") else ("" if v is None else str(v))


def to_csv(employees: QuerySet[Employee], *, with_sensitive: bool = False) -> str:
    cols = LIST_COLUMNS + (SENSITIVE_COLUMNS if with_sensitive else [])
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";")
    writer.writerow(cols)
    for e in employees.select_related("unit", "job"):
        writer.writerow([_value(e, c) for c in cols])
    return buf.getvalue()


def to_hr_open(employees: QuerySet[Employee], *, with_sensitive: bool = False) -> list[dict]:
    """HR Open Standards 4.x shapes (Person + Employment), restricted to what Omni holds."""
    out = []
    for e in employees.select_related("unit", "job", "entity"):
        person = {
            "id": {"value": e.number, "schemeId": "omni.employee"},
            "name": {"given": e.first_names, "family": e.last_name, "preferredFamily": e.usage_name or None},
            "gender": {"1": "male", "2": "female"}.get(e.sex),
            "birthDate": e.birth_date.isoformat(),
            "citizenship": [c for c in (e.nationality, e.second_nationality) if c],
            "communication": {"email": [x for x in (e.work_email, e.personal_email) if x],
                              "phone": [x for x in (e.phone, e.work_phone) if x]},
        }
        if with_sensitive:
            person["identifiers"] = [i for i in (
                {"value": e.social_security_number, "schemeId": "social_security"} if e.social_security_number
                else None, {"value": e.id_number, "schemeId": e.id_type or "identity"} if e.id_number else None) if i]
        c = contract_in_force(e)
        employment = {
            "employer": {"name": e.entity.name},
            "status": e.status,
            "start": e.hired_on.isoformat() if e.hired_on else None,
            "end": e.left_on.isoformat() if e.left_on else None,
            "organization": e.unit.name if e.unit else None,
            "position": {"title": e.job.name if e.job else None, "code": e.job.isco_code if e.job else None,
                         "codeScheme": "ISCO-08"},
            "contract": ({"type": c.contract_type.code, "start": c.starts_on.isoformat(),
                          "end": c.ends_on.isoformat() if c.ends_on else None,
                          "hoursPerWeek": str(c.weekly_hours)} if c else None),
        }
        out.append({"person": person, "employment": employment})
    return out
