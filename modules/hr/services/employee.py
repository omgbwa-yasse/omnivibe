"""F03, F04, F19, F20 — employee file, family, personal data, delegated scopes."""
from __future__ import annotations

import datetime as dt
import unicodedata
from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit, sequences
from omni.core.models import Entity

from .. import events
from .. import permissions as perms
from ..models import SENSITIVE_FIELDS, Dependent, EmergencyContact, Employee, HrScope
from ..selectors import can_on
from ..settings import as_int, setting
from .common import actor_or_none, check_unit, notify, require, require_on, save
from .reference import validate_metadata

EDITABLE = ("employee_type", "last_name", "first_names", "usage_name", "sex", "birth_date", "birth_place", "nationality",
            "second_nationality", "marital_status", "education_level", "languages", "address", "phone",
            "personal_email", "work_email", "work_phone", "social_security_number", "id_type", "id_number",
            "id_expires_on", "bank_name", "bank_account", "mobile_money", "user", "party_id", "metadata", "tags")
IDENTITY = ("last_name", "first_names", "sex", "birth_date", "nationality")


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode()
    return " ".join(text.lower().replace("-", " ").split())


def possible_duplicates(*, entity_id: int, last_name: str, first_names: str, birth_date: dt.date | None,
                        social_security_number: str = "", id_number: str = "",
                        exclude_id=None) -> list[Employee]:
    """RG05 — same normalised name + birth date, or same social security / identity number (organisation-wide)."""
    org_id = Entity.objects.filter(pk=entity_id).values_list("organisation_id", flat=True).first()
    qs = Employee.objects.filter(entity__organisation_id=org_id, anonymized_at__isnull=True)
    if exclude_id:
        qs = qs.exclude(pk=exclude_id)
    cond = Q(pk__in=[])
    if social_security_number:
        cond |= Q(social_security_number=social_security_number)
    if id_number:
        cond |= Q(id_number=id_number)
    if birth_date:
        cond |= Q(birth_date=birth_date, last_name__iexact=last_name.strip())
    found = list(qs.filter(cond)[:20])
    wanted = normalize(f"{last_name} {first_names}")
    return [e for e in found if e.social_security_number == social_security_number and social_security_number
            or e.id_number == id_number and id_number
            or normalize(f"{e.last_name} {e.first_names}") == wanted]


def _validate(employee: Employee) -> None:
    errors: dict[str, list[str]] = {}
    employee.last_name = (employee.last_name or "").strip()
    employee.first_names = (employee.first_names or "").strip()
    try:
        employee.full_clean(exclude=["number"])
    except ValidationError as e:
        errors.update(e.message_dict)
    if employee.employee_type_id and employee.employee_type.entity_id != employee.entity_id:
        errors["employee_type"] = [_("Choose a type of this entity.")]
    if employee.birth_date and employee.birth_date > timezone.localdate():
        errors["birth_date"] = [_("The birth date is in the future.")]
    if employee.nationality and len(employee.nationality) != 2:
        errors["nationality"] = [_("Use the 2-letter country code (ISO 3166).")]
    if errors:
        raise ValidationError(errors)
    employee.nationality = employee.nationality.upper()
    employee.second_nationality = (employee.second_nationality or "").upper()
    if employee.employee_type_id:
        employee.metadata = validate_metadata(employee.employee_type_id, employee.metadata or {})


def check_age(employee: Employee, on: dt.date) -> bool:
    """RG06 — refused under P23; True when a parental authorisation is required (under P30)."""
    age = employee.age_on(on)
    if age < as_int("age.minimum", employee.entity_id):
        raise ValidationError({"birth_date": [_("Below the minimum age for employment.")]})
    return age < as_int("age.majority", employee.entity_id)


# ── F03 ───────────────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def create_employee(*, actor, entity_id: int, data: dict[str, Any], confirm_not_duplicate: str = "",
                    system: bool = False) -> Employee:
    """F03 — Create the file; the number (P01) is given on save. Duplicates (RG05) must be confirmed with a reason."""
    require(actor, perms.ADD, entity_id=entity_id, system=system)
    unknown = sorted(set(data) - set(EDITABLE) - {"employee_type_id"})
    if unknown:
        raise ValidationError({f: [_("This field cannot be set here.")] for f in unknown})
    author = actor_or_none(actor)
    employee = Employee(entity_id=entity_id, created_by=author, updated_by=author, **data)
    _validate(employee)
    dups = possible_duplicates(entity_id=entity_id, last_name=employee.last_name, first_names=employee.first_names,
                               birth_date=employee.birth_date,
                               social_security_number=employee.social_security_number,
                               id_number=employee.id_number)
    if dups and not confirm_not_duplicate.strip():
        raise ValidationError({"duplicate": [_("Possible duplicate: %(list)s. Confirm with a reason.") % {
            "list": ", ".join(str(d) for d in dups[:5])}], "duplicate_ids": [str(d.pk) for d in dups[:5]]})
    employee.number = sequences.next_number(name="hr_employee", pattern=setting("numbering.employee_pattern",
                                                                                entity_id),
                                            entity=Entity.objects.get(pk=entity_id), on=timezone.localdate(),
                                            reset="never")
    employee.save()
    audit.log(actor=actor, action=events.EMPLOYEE_CREATED, obj=employee,
              data={"number": employee.number, "duplicate_confirmed": confirm_not_duplicate.strip() or None,
                    "system": system})
    events.emit(events.EMPLOYEE_CREATED, **events.employee_payload(employee, actor))
    return employee


@transaction.atomic
def update_employee(*, actor, employee: Employee, changes: dict[str, Any], reason: str = "") -> Employee:
    """F03 — Edit; identity fields need a reason (traced); sensitive fields need hr.view_sensitive."""
    employee = Employee.objects.select_for_update().get(pk=employee.pk)
    require_on(actor, perms.CHANGE, employee)
    if employee.anonymized_at:
        raise ValidationError({"__all__": [_("This file is anonymised.")]})
    forbidden = sorted(set(changes) - set(EDITABLE) - {"employee_type_id", "user_id"})
    if forbidden:
        raise ValidationError({f: [_("This field cannot be changed.")] for f in forbidden})
    if set(changes) & set(SENSITIVE_FIELDS) and not can_on(actor, perms.VIEW_SENSITIVE, employee):
        raise ValidationError({f: [_("You cannot change this field.")] for f in set(changes) & set(SENSITIVE_FIELDS)})
    before = {f: getattr(employee, f) for f in changes}
    for f, v in changes.items():
        setattr(employee, f, v)
    _validate(employee)
    changed = [f for f in changes if before[f] != getattr(employee, f)]
    if not changed:
        return employee
    if set(changed) & set(IDENTITY) and employee.status != Employee.Status.DRAFT and not reason.strip():
        raise ValidationError({"reason": [_("Give the reason for changing the identity.")]})
    save(employee, actor, changed)
    audit.log(actor=actor, action=events.EMPLOYEE_UPDATED, obj=employee,
              data={"fields": changed, "reason": reason.strip() or None,
                    "old": {f: str(before[f]) for f in changed if f not in SENSITIVE_FIELDS},
                    "new": {f: str(getattr(employee, f)) for f in changed if f not in SENSITIVE_FIELDS}})
    events.emit(events.EMPLOYEE_UPDATED, **events.employee_payload(employee, actor, fields=changed))
    return employee


@transaction.atomic
def delete_draft_employee(*, actor, employee: Employee) -> None:
    """S05 — only a draft file that never had a contract (guards.py refuses everything else)."""
    require_on(actor, perms.CHANGE, employee)
    if employee.status != Employee.Status.DRAFT or employee.contracts.exists():
        raise ValidationError({"__all__": [_("An employee who had a contract is never deleted: record the exit.")]})
    audit.log(actor=actor, action="hr.employee_deleted", obj=employee, data={"number": employee.number})
    employee.delete()


def log_sensitive_view(*, actor, employee: Employee) -> None:
    """F19 — every reading of sensitive fields by someone else than the employee is journaled."""
    if getattr(actor, "pk", None) != employee.user_id:
        audit.log(actor=actor, action="hr.sensitive_viewed", obj=employee)


# ── F04 ───────────────────────────────────────────────────────────────────────────────────────
def children_in_charge(employee: Employee, on: dt.date) -> int:
    """RG08 — children under P24, or under P25 at school, or disabled; within their declared dates."""
    limit, school = as_int("dependents.child_age_limit", employee.entity_id), \
        as_int("dependents.school_age_limit", employee.entity_id)
    count = 0
    for d in employee.dependents.filter(relation=Dependent.Relation.CHILD):
        if d.dependent_from and d.dependent_from > on or d.dependent_until and d.dependent_until < on:
            continue
        if d.birth_date is None:
            continue
        age = on.year - d.birth_date.year - ((on.month, on.day) < (d.birth_date.month, d.birth_date.day))
        if d.disabled or age < limit or (d.in_school and age < school):
            count += 1
    return count


@transaction.atomic
def save_dependent(*, actor, employee: Employee, data: dict[str, Any], dependent: Dependent | None = None) -> Dependent:
    require_on(actor, perms.CHANGE, employee)
    if not can_on(actor, perms.VIEW_SENSITIVE, employee):
        raise ValidationError({"__all__": [_("Family data are sensitive.")]})
    d = dependent or Dependent(entity_id=employee.entity_id, employee=employee, created_by=actor_or_none(actor))
    for k, v in data.items():
        setattr(d, k, v)
    d.full_clean(exclude=["employee"])
    if d.relation == Dependent.Relation.SPOUSE:
        today = timezone.localdate()
        spouses = employee.dependents.filter(relation=Dependent.Relation.SPOUSE).exclude(pk=d.pk).filter(
            Q(dependent_until__isnull=True) | Q(dependent_until__gte=today)).count()
        if spouses + 1 > as_int("dependents.max_spouses", employee.entity_id):   # RG09
            raise ValidationError({"relation": [_("Maximum number of spouses reached.")]})
    d.updated_by = actor_or_none(actor)
    d.save()
    audit.log(actor=actor, action=events.DEPENDENTS_CHANGED, obj=employee, data={"dependent": str(d.pk)})
    events.emit(events.DEPENDENTS_CHANGED, **events.employee_payload(
        employee, actor, children_in_charge=children_in_charge(employee, timezone.localdate())))
    return d


@transaction.atomic
def remove_dependent(*, actor, dependent: Dependent) -> None:
    employee = dependent.employee
    require_on(actor, perms.CHANGE, employee)
    if not can_on(actor, perms.VIEW_SENSITIVE, employee):
        raise ValidationError({"__all__": [_("Family data are sensitive.")]})
    dependent.delete()
    audit.log(actor=actor, action=events.DEPENDENTS_CHANGED, obj=employee, data={"removed": True})
    events.emit(events.DEPENDENTS_CHANGED, **events.employee_payload(
        employee, actor, children_in_charge=children_in_charge(employee, timezone.localdate())))


@transaction.atomic
def save_emergency_contact(*, actor, employee: Employee, name: str, phone: str, relation: str = "",
                           contact: EmergencyContact | None = None) -> EmergencyContact:
    require_on(actor, perms.CHANGE, employee)
    if contact is None and employee.emergency_contacts.count() >= 3:
        raise ValidationError({"__all__": [_("At most three people to notify.")]})
    c = contact or EmergencyContact(entity_id=employee.entity_id, employee=employee)
    c.name, c.phone, c.relation = name.strip(), phone.strip(), relation.strip()
    c.full_clean(exclude=["employee"])
    c.save()
    return c


# ── F19 ───────────────────────────────────────────────────────────────────────────────────────
def personal_data_export(*, actor, employee: Employee) -> dict[str, Any]:
    """F19 — full file for an access request (JSON; the API also offers it as a file)."""
    require_on(actor, perms.EXPORT_PERSONAL, employee)
    audit.log(actor=actor, action="hr.personal_data_exported", obj=employee)
    fields = [f.name for f in Employee._meta.concrete_fields if f.name not in ("metadata",)]
    return {
        "employee": {f: _plain(getattr(employee, f if not f.endswith("_id") else f)) for f in fields},
        "metadata": employee.metadata,
        "dependents": [{"relation": d.relation, "name": str(d), "birth_date": _plain(d.birth_date)}
                       for d in employee.dependents.all()],
        "emergency_contacts": [{"name": c.name, "phone": c.phone, "relation": c.relation}
                               for c in employee.emergency_contacts.all()],
        "contracts": [{"number": c.number, "type": c.contract_type.name, "starts_on": _plain(c.starts_on),
                       "ends_on": _plain(c.ends_on), "status": c.status, "base_salary": str(c.base_salary)}
                      for c in employee.contracts.select_related("contract_type")],
        "movements": [{"kind": m.kind, "effective_on": _plain(m.effective_on), "status": m.status}
                      for m in employee.movements.all()],
        "documents": [{"type": d.document_type.name, "name": d.original_name, "expires_on": _plain(d.expires_on)}
                      for d in employee.documents.select_related("document_type").exclude(status="deleted")],
    }


def _plain(v):
    if isinstance(v, (dt.date, dt.datetime)):
        return v.isoformat()
    if hasattr(v, "pk"):
        return str(v.pk)
    return v if isinstance(v, (str, int, float, bool, type(None))) else str(v)


ANONYMIZED = {"first_names": "", "usage_name": "", "birth_place": "", "marital_status": "", "address": "",
              "phone": "", "personal_email": "", "work_email": "", "work_phone": "", "social_security_number": "",
              "id_type": "", "id_number": "", "id_expires_on": None, "bank_name": "", "bank_account": "",
              "mobile_money": "", "languages": "", "metadata": {}, "tags": [], "party_id": "", "rehire_note": ""}


@transaction.atomic
def anonymize(*, employee: Employee, full: bool = False) -> Employee:
    """RG32 — after P17 years: personal non-legal data erased, files and family removed. `full` (after P18):
    the identity on the register too (name replaced by the number)."""
    for f, v in ANONYMIZED.items():
        setattr(employee, f, v)
    if full:
        employee.last_name = f"ANONYME {employee.number}"
        employee.birth_date = employee.birth_date.replace(month=1, day=1)
    employee.anonymized_at = employee.anonymized_at or timezone.now()
    employee.user = None
    employee.save()
    employee.dependents.all().delete()
    employee.emergency_contacts.all().delete()
    for doc in employee.documents.all():
        doc.file.delete(save=False)
    employee.documents.all().delete()
    audit.log(actor=None, action="hr.employee_anonymized", obj=employee, data={"full": full})
    return employee


# ── F20 ───────────────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def set_scope(*, actor, entity_id: int, user_id: int, unit_id: int, include_children: bool = True,
              valid_from: dt.date | None = None, valid_until: dt.date | None = None) -> HrScope:
    require(actor, perms.ADMIN, entity_id=entity_id)
    check_unit(entity_id, unit_id)
    scope, _created = HrScope.objects.update_or_create(
        user_id=user_id, unit_id=unit_id,
        defaults={"entity_id": entity_id, "include_children": include_children, "valid_from": valid_from,
                  "valid_until": valid_until})
    audit.log(actor=actor, action="hr.scope_set", obj=scope, data={"user": user_id, "unit": unit_id})
    return scope


def welcome(employee: Employee, actor) -> None:
    """N01 — file created: the line managers of the unit are told."""
    from .common import managers_of
    notify("N01", employee, title=_("New employee file: %(n)s") % {"n": employee.full_name},
           recipients=managers_of(employee), actor=actor)
