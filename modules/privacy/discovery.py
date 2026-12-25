"""F07 — find the personal data of a data subject across Omni modules (extension point `personal_data_finders`).

A module registers `finder(entity_id, *, email, phone, name) -> list[Found]`. Finders only read; they return
what exists and where, never the data itself, so the DPO opens each record with their own rights.
"""
from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import asdict, dataclass

from django.apps import apps


@dataclass(frozen=True)
class Found:
    module: str
    kind: str
    id: str
    label: str
    link: str = ""


Finder = Callable[..., list[Found]]
_finders: dict[str, Finder] = {}


def register(name: str, finder: Finder) -> None:
    _finders[name] = finder


def _contacts(entity_id: int, *, email: str, phone: str, name: str) -> list[Found]:
    if not apps.is_installed("modules.contacts"):
        return []
    from django.db.models import Q

    from modules.contacts.models import Contact, phone_digits
    q = Q()
    if email:
        q |= Q(email__iexact=email)
    if phone and len(phone_digits(phone)) >= 6:
        q |= Q(phone_digits__endswith=phone_digits(phone)[-9:])
    if name and len(name) >= 3:
        q |= Q(name__iexact=name)
    if not q:
        return []
    return [Found("contacts", "contact", str(c.pk), c.name, f"/contacts/{c.pk}")
            for c in Contact.objects.filter(entity_id=entity_id).filter(q)[:50]]


def _users(entity_id: int, *, email: str, phone: str, name: str) -> list[Found]:
    if not email:
        return []
    from omni.core.permissions import entity_members
    return [Found("users", "user", str(u.pk), u.get_full_name() or u.username, "/users")
            for u in entity_members(entity_id).filter(email__iexact=email)[:10]]


def _digits(phone: str) -> str:
    return re.sub(r"\D", "", phone or "")[-9:]


def _hr(entity_id: int, *, email: str, phone: str, name: str) -> list[Found]:
    """Employees (module 31): personal or work email, phone, last name + first names."""
    if not apps.is_installed("modules.hr"):
        return []
    from django.db.models import Q

    from modules.hr.models import Employee
    q = Q()
    if email:
        q |= Q(personal_email__iexact=email) | Q(work_email__iexact=email)
    key = _digits(phone)
    if len(key) >= 6:                       # phones are stored as typed: compare digits only
        base = Employee.objects.filter(entity_id=entity_id, anonymized_at__isnull=True)
        ids = [pk for pk, a, b in base.exclude(phone="", work_phone="").values_list("pk", "phone", "work_phone")
               if key in (_digits(a), _digits(b))]
        q |= Q(pk__in=ids)
    if name and len(name) >= 3:
        parts = name.split()
        q |= Q(last_name__iexact=name) | Q(last_name__iexact=parts[-1], first_names__icontains=parts[0]) \
            | Q(last_name__iexact=parts[0], first_names__icontains=parts[-1])
    if not q:
        return []
    return [Found("hr", "employee", str(e.pk), e.full_name, f"/hr/{e.pk}")
            for e in Employee.objects.filter(entity_id=entity_id, anonymized_at__isnull=True).filter(q)[:20]]


def _recruitment(entity_id: int, *, email: str, phone: str, name: str) -> list[Found]:
    """Candidates (module 34)."""
    if not apps.is_installed("modules.recruitment"):
        return []
    from django.db.models import Q

    from modules.recruitment.models import Candidate
    q = Q()
    if email:
        q |= Q(email__iexact=email)
    if len(_digits(phone)) >= 6:
        q |= Q(phone_key__endswith=_digits(phone))
    if name and len(name) >= 3:
        parts = name.split()
        q |= Q(last_name__iexact=name) | Q(last_name__iexact=parts[-1], first_names__icontains=parts[0]) \
            | Q(last_name__iexact=parts[0], first_names__icontains=parts[-1])
    if not q:
        return []
    return [Found("recruitment", "candidate", str(c.pk), f"{c.last_name.upper()} {c.first_names}".strip(),
                  f"/recruitment/candidates?id={c.pk}")
            for c in Candidate.objects.filter(entity_id=entity_id).filter(q)[:20]]


def _hospital(entity_id: int, *, email: str, phone: str, name: str) -> list[Found]:
    """Patients (module 39): the medical record of a contact found above."""
    if not apps.is_installed("modules.hospital"):
        return []
    from modules.hospital.models import Patient
    ids = [f.id for f in _contacts(entity_id, email=email, phone=phone, name=name)]
    if not ids:
        return []
    return [Found("hospital", "patient", str(p.pk), f"{p.number} {p.contact.name}".strip(),
                  f"/apps/hospital/patients/{p.pk}")
            for p in Patient.objects.filter(entity_id=entity_id, contact_id__in=ids).select_related("contact")[:20]]


register("contacts", _contacts)
register("users", _users)
register("hr", _hr)
register("recruitment", _recruitment)
register("hospital", _hospital)


def find(entity_id: int, *, email: str = "", phone: str = "", name: str = "") -> list[dict]:
    email = (email or "").strip()
    if email and not re.fullmatch(r"[^@\s]+@[^@\s]+", email):
        email = ""
    out: list[Found] = []
    for finder in _finders.values():
        out += finder(entity_id, email=email, phone=(phone or "").strip(), name=(name or "").strip())
    return [asdict(f) for f in out]
