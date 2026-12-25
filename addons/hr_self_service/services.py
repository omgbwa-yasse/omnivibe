"""Add-on hr_self_service — RG01 an employee sees only their own file (linked user), bank details masked; RG02 they
ask a change of a field listed in P01, one pending request per field; RG03 fields of P02 apply at once (never bank
details), the others wait for HR (hr.change_employee), who cannot decide their own request; RG04 the file changes
only on approval, through the model validation, and every decision is audited."""
from __future__ import annotations

from django.db.models import Q

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from modules.hr import permissions as HP
from modules.hr.interface import employee_for_user
from modules.hr.models import Employee
from omni.core import audit
from omni.core.permissions import PermissionDenied, ensure_perm
from omni.core.settings import get_setting

from .models import ChangeRequest as CR

NAME = "hr_self_service"
LABELS = {"phone": "Téléphone", "personal_email": "E-mail personnel", "address": "Adresse",
          "marital_status": "Situation familiale", "bank_name": "Banque", "bank_account": "Compte bancaire / IBAN",
          "mobile_money": "Numéro mobile money", "languages": "Langues", "education_level": "Niveau d'études"}
SENSITIVE = {"bank_account", "bank_name", "mobile_money"}


def _list(key: str, entity_id: int) -> list[str]:
    raw = str(get_setting(NAME, key, entity=entity_id) or "")
    return [f.strip() for f in raw.split(",") if f.strip() in LABELS]


def mask(field: str, value: str) -> str:
    if field in ("bank_account", "mobile_money") and value:
        return "•" * max(0, len(value) - 4) + value[-4:]
    return value


def me(user, entity_id: int) -> Employee:
    e = employee_for_user(user.pk, entity_id)
    if e is None and user.email:
        # Not linked yet: a single unlinked file with the account's email is that person — link it once.
        found = list(Employee.objects.filter(entity_id=entity_id, user__isnull=True)
                     .filter(Q(work_email__iexact=user.email) | Q(personal_email__iexact=user.email))[:2])
        if len(found) == 1:
            e = found[0]
            Employee.objects.filter(pk=e.pk).update(user=user)
    if e is None:
        raise PermissionDenied("Aucun dossier salarié n'est lié à votre compte.")
    return e


def file_of(e: Employee) -> dict:
    """RG01."""
    contract = e.contracts.exclude(status="draft").order_by("-starts_on").first()
    allowed = _list("fields", e.entity_id)
    return {
        "employee": {"id": str(e.pk), "number": e.number, "name": e.full_name, "status": e.status,
                     "status_label": str(e.get_status_display()), "job": str(e.job or ""), "unit": str(e.unit or ""),
                     "hired_on": e.hired_on.isoformat() if e.hired_on else None,
                     "work_email": e.work_email, "work_phone": e.work_phone},
        "contract": {"type": str(contract.contract_type), "starts_on": contract.starts_on.isoformat(),
                     "ends_on": contract.ends_on.isoformat() if contract.ends_on else None,
                     "status": str(contract.get_status_display())} if contract else None,
        "fields": [{"field": f, "label": LABELS[f], "value": mask(f, str(getattr(e, f) or "")),
                    "choices": [{"value": v, "label": str(lbl)} for v, lbl in Employee._meta.get_field(f).choices]
                    if Employee._meta.get_field(f).choices else None,
                    "pending": CR.objects.filter(employee=e, field=f, state=CR.State.PENDING).exists()}
                   for f in allowed],
        "requests": [row(r) for r in CR.objects.filter(employee=e)[:20]],
    }


def row(r: CR, *, reveal: bool = False) -> dict:
    show = (lambda v: v) if reveal else (lambda v: mask(r.field, v))
    return {"id": r.pk, "employee": r.employee.full_name, "field": r.field, "label": LABELS.get(r.field, r.field),
            "old_value": show(r.old_value), "new_value": show(r.new_value), "note": r.note, "state": r.state,
            "state_label": str(r.get_state_display()), "reason": r.reason, "created_at": r.created_at.isoformat(),
            "decided_at": r.decided_at.isoformat() if r.decided_at else None}


def _apply(e: Employee, field: str, value: str) -> None:
    setattr(e, field, value)
    try:
        e.full_clean(validate_unique=False, validate_constraints=False,
                     exclude=[f.name for f in Employee._meta.fields if f.name != field])
    except ValidationError as err:
        raise ValidationError({"value": [m for v in err.message_dict.values() for m in v]}) from None
    e.save(update_fields=[field, "updated_at"])


@transaction.atomic
def ask(*, user, entity_id: int, field: str, value: str, note: str = "") -> CR:
    """RG02 / RG03."""
    e = Employee.objects.select_for_update().get(pk=me(user, entity_id).pk)
    if field not in _list("fields", entity_id):
        raise ValidationError({"field": ["Ce champ ne peut pas être modifié depuis l'espace salarié."]})
    value = (value or "").strip()
    if value == str(getattr(e, field) or ""):
        raise ValidationError({"value": ["C'est déjà la valeur enregistrée."]})
    if CR.objects.filter(employee=e, field=field, state=CR.State.PENDING).exists():
        raise ValidationError({"field": ["Une demande est déjà en attente pour ce champ."]})
    r = CR.objects.create(entity_id=entity_id, employee=e, field=field, old_value=str(getattr(e, field) or ""),
                          new_value=value, note=note[:300])
    if field in _list("auto_approve", entity_id) and field not in SENSITIVE:
        _apply(e, field, value)
        r.state, r.decided_at = CR.State.APPROVED, timezone.now()
        r.save(update_fields=["state", "decided_at"])
    audit.log(actor=user, action="hr_self_service.asked", obj=e, entity_id=entity_id,
              data={"field": field, "request": r.pk, "state": r.state})
    return r


@transaction.atomic
def decide(*, actor, request: CR, approve: bool, reason: str = "") -> CR:
    """RG03 / RG04."""
    ensure_perm(actor, HP.CHANGE, entity_id=request.entity_id)
    r = CR.objects.select_for_update().select_related("employee").get(pk=request.pk)
    if r.state != CR.State.PENDING:
        raise ValidationError({"state": ["Cette demande est déjà traitée."]})
    if r.employee.user_id == actor.pk:
        raise PermissionDenied("Vous ne pouvez pas valider votre propre demande.")
    if not approve and not reason.strip():
        raise ValidationError({"reason": ["Indiquez le motif du refus."]})
    if approve:
        _apply(r.employee, r.field, r.new_value)
    r.state = CR.State.APPROVED if approve else CR.State.REJECTED
    r.decided_by, r.decided_at, r.reason = actor, timezone.now(), reason.strip()[:300]
    r.save(update_fields=["state", "decided_by", "decided_at", "reason"])
    audit.log(actor=actor, action="hr_self_service.decided", obj=r.employee, entity_id=r.entity_id,
              data={"field": r.field, "request": r.pk, "state": r.state})
    return r


def cancel(*, user, request: CR) -> CR:
    if request.employee.user_id != user.pk or request.state != CR.State.PENDING:
        raise PermissionDenied("Seule une demande en attente de votre dossier peut être annulée.")
    request.state = CR.State.CANCELLED
    request.save(update_fields=["state"])
    return request
