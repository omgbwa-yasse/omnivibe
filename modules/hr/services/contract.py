"""F05–F09 — contracts, amendments, suspensions, probation (docs/05-etats.md, Contract and ContractAmendment)."""
from __future__ import annotations

import calendar
import datetime as dt
from decimal import Decimal
from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit, sequences
from omni.core.errors import InvalidTransition

from .. import events
from .. import permissions as perms
from ..models import (
    CollectiveAgreement,
    Contract,
    ContractAmendment,
    ContractSuspension,
    ContractType,
    Employee,
    JobAssignment,
    ProbationRule,
    SuspensionReason,
)
from ..selectors import conditions_on
from ..settings import as_bool, setting
from .common import actor_or_none, check_unit, hr_officers_of, managers_of, notify, require_on, save, \
    separation_of_duties
from .reference import grade_on

C = Contract.Status
A = ContractAmendment.Status
CONTRACT_FIELDS = ("contract_type", "starts_on", "ends_on", "job", "unit", "position", "work_location", "agreement",
                   "category", "step", "base_salary", "currency", "weekly_hours", "probation_end", "clauses",
                   "visa_date", "visa_reference")


def add_months(day: dt.date, months: int) -> dt.date:
    m = day.month - 1 + months
    year, month = day.year + m // 12, m % 12 + 1
    return day.replace(year=year, month=month, day=min(day.day, calendar.monthrange(year, month)[1]))


def months_between(start: dt.date, end: dt.date) -> int:
    """Whole months from `start` to the day after `end` (a contract from 01/01 to 31/12 lasts 12 months)."""
    after = end + dt.timedelta(days=1)
    return (after.year - start.year) * 12 + after.month - start.month - (1 if after.day < start.day else 0)


def _locked(contract: Contract) -> Contract:
    return Contract.objects.select_for_update().select_related("employee", "contract_type").get(pk=contract.pk)


# ── Rules ─────────────────────────────────────────────────────────────────────────────────────
def check_minimum(*, entity_id: int, agreement_id, category: str, step: str, salary: Decimal | None,
                  on: dt.date) -> str | None:
    """RG03 — returns a warning (P22 = warn) or raises (P22 = block)."""
    if not agreement_id or not category or salary is None:
        return None
    grade = grade_on(agreement_id=agreement_id, category=category, step=step, on=on)
    if grade is None or salary >= grade.minimum_salary:
        return None
    msg = _("Salary below the minimum of %(g)s (%(m)s).") % {"g": f"{category}{step}", "m": grade.minimum_salary}
    if setting("salary.minimum_policy", entity_id) == "block":
        raise ValidationError({"base_salary": [msg]})
    return msg


def _chain(contract: Contract) -> list[Contract]:
    out, c = [], contract.renewal_of
    while c is not None:
        out.append(c)
        c = c.renewal_of
    return out


def check_fixed_term(contract: Contract, *, ends_on: dt.date | None = None) -> None:
    """RG11 (cumulated duration, renewals) and RG13 (end date)."""
    ctype = contract.contract_type
    end = ends_on or contract.ends_on
    if ctype.has_end and not end:
        raise ValidationError({"ends_on": [_("A fixed-term contract needs an end date.")]})
    if not ctype.has_end and end:
        raise ValidationError({"ends_on": [_("A permanent contract has no end date.")]})
    if not ctype.has_end or end is None:
        return
    chain = _chain(contract)
    start = min([contract.starts_on, *[c.starts_on for c in chain]])
    if ctype.max_duration_months and months_between(start, end) > ctype.max_duration_months:
        raise ValidationError({"ends_on": [_("Beyond the maximum length of this contract type (%(m)s months): "
                                             "consider a permanent contract.") % {"m": ctype.max_duration_months}]})
    saved = not contract._state.adding
    renewals = len(chain) + (contract.amendments.filter(kind="extension", status=A.APPLIED).count() if saved else 0)
    if ends_on is not None and saved:
        renewals += 1           # this extension
    if ctype.max_renewals is not None and renewals > ctype.max_renewals:
        raise ValidationError({"ends_on": [_("Maximum number of renewals reached (%(n)s).") % {
            "n": ctype.max_renewals}]})


def probation_rule(contract: Contract) -> ProbationRule | None:
    rules = ProbationRule.objects.filter(contract_type=contract.contract_type)
    return rules.filter(category=contract.category).first() or rules.filter(category="").first()


def check_probation(contract: Contract, *, end: dt.date | None = None, renewal: bool = False) -> None:
    """RG12 — length ≤ maximum of the rule; renewals ≤ maximum."""
    end = end or contract.probation_end
    if end is None:
        return
    if end < contract.starts_on:
        raise ValidationError({"probation_end": [_("The probation ends before the contract starts.")]})
    rule = probation_rule(contract)
    if rule is None:
        return
    renewals = contract.probation_renewals + (1 if renewal else 0)
    if renewals > rule.max_renewals:
        raise ValidationError({"probation_end": [_("The probation cannot be renewed again.")]})
    limit = add_months(contract.starts_on, rule.max_months * (1 + renewals)) - dt.timedelta(days=1)
    if end > limit:
        raise ValidationError({"probation_end": [_("The probation is longer than allowed (until %(d)s).") % {
            "d": limit.strftime("%d/%m/%Y")}]})


def check_overlap(contract: Contract) -> None:
    """RG10 — one contract in force per employee and entity at any date."""
    end = contract.ends_on or dt.date.max
    others = Contract.objects.filter(employee_id=contract.employee_id, entity_id=contract.entity_id,
                                     status__in=[C.SIGNED, C.ACTIVE]).exclude(pk=contract.pk)
    if others.filter(starts_on__lte=end).filter(Q(ends_on__isnull=True) | Q(ends_on__gte=contract.starts_on)).exists():
        raise ValidationError({"starts_on": [_("The employee already has a contract in force over this period.")]})


def _validate(contract: Contract) -> list[str]:
    errors: dict[str, list[str]] = {}
    try:
        contract.full_clean(exclude=["number"])
    except ValidationError as e:
        errors.update(e.message_dict)
    if errors:
        raise ValidationError(errors)
    check_unit(contract.entity_id, contract.unit_id)
    for field in ("contract_type", "job", "agreement"):
        obj = getattr(contract, field)
        if obj is not None and obj.entity_id != contract.entity_id:
            raise ValidationError({field: [_("Choose a value of this entity.")]})
    if contract.position_id and contract.position.unit.entity_id != contract.entity_id:
        raise ValidationError({"position": [_("Choose a position of this entity.")]})
    check_fixed_term(contract)
    check_probation(contract)
    check_overlap(contract)
    warning = check_minimum(entity_id=contract.entity_id, agreement_id=contract.agreement_id,
                            category=contract.category, step=contract.step, salary=contract.base_salary,
                            on=contract.starts_on)
    return [warning] if warning else []


# ── F05 ───────────────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def create_contract(*, actor, employee: Employee, data: dict[str, Any], renewal_of: Contract | None = None,
                    system: bool = False) -> tuple[Contract, list[str]]:
    """F05 — Draft contract, numbered (P02). Returns (contract, warnings)."""
    employee = Employee.objects.select_for_update().get(pk=employee.pk)
    require_on(actor, perms.ADD_CONTRACT, employee, system=system)
    unknown = sorted(set(data) - set(CONTRACT_FIELDS) - {f"{f}_id" for f in CONTRACT_FIELDS})
    if unknown:
        raise ValidationError({f: [_("This field cannot be set here.")] for f in unknown})
    author = actor_or_none(actor)
    contract = Contract(entity_id=employee.entity_id, employee=employee, created_by=author, updated_by=author,
                        renewal_of=renewal_of, **data)
    if not contract.currency:
        contract.currency = employee.entity.currency
    if contract.agreement_id is None and (code := setting("agreement.default", employee.entity_id)):
        contract.agreement = CollectiveAgreement.objects.filter(entity_id=employee.entity_id, code=code).first()
    if contract.category == "" and contract.job_id:
        contract.category = contract.job.default_category
    if contract.probation_end is None and contract.contract_type_id and (rule := probation_rule(contract)):
        contract.probation_end = add_months(contract.starts_on, rule.max_months) - dt.timedelta(days=1)
    warnings = _validate(contract)
    contract.number = sequences.next_number(name="hr_contract", pattern=setting("numbering.contract_pattern",
                                                                                employee.entity_id),
                                            entity=employee.entity, on=timezone.localdate(), reset="yearly",
                                            type_code=contract.contract_type.code)
    contract.probation_status = Contract.Probation.RUNNING if contract.probation_end else Contract.Probation.NONE
    contract.save()
    audit.log(actor=actor, action="hr.contract_created", obj=contract,
              data={"number": contract.number, "warnings": warnings, "renewal_of": str(renewal_of.pk)
                    if renewal_of else None})
    return contract, warnings


@transaction.atomic
def update_contract(*, actor, contract: Contract, changes: dict[str, Any]) -> tuple[Contract, list[str]]:
    """F05 — Only a draft changes; afterwards, an amendment (F07)."""
    contract = _locked(contract)
    require_on(actor, perms.ADD_CONTRACT, contract.employee)
    if contract.status != C.DRAFT:
        raise InvalidTransition(contract.status, "update")
    forbidden = sorted(set(changes) - set(CONTRACT_FIELDS) - {f"{f}_id" for f in CONTRACT_FIELDS})
    if forbidden:
        raise ValidationError({f: [_("This field cannot be changed.")] for f in forbidden})
    for f, v in changes.items():
        setattr(contract, f, v)
    warnings = _validate(contract)
    contract.probation_status = Contract.Probation.RUNNING if contract.probation_end else Contract.Probation.NONE
    save(contract, actor, [*{f.removesuffix("_id") for f in changes}, "probation_status"])
    audit.log(actor=actor, action="hr.contract_updated", obj=contract, data={"fields": sorted(changes)})
    return contract, warnings


@transaction.atomic
def cancel_contract(*, actor, contract: Contract, reason: str) -> Contract:
    contract = _locked(contract)
    require_on(actor, perms.ADD_CONTRACT, contract.employee)
    if contract.status not in (C.DRAFT, C.SIGNED) or contract.status == C.SIGNED and \
            contract.starts_on <= timezone.localdate():
        raise InvalidTransition(contract.status, "cancel")
    if not reason.strip():
        raise ValidationError({"reason": [_("Give the reason for cancelling.")]})
    contract.status, contract.cancel_reason = C.CANCELLED, reason.strip()
    save(contract, actor, ["status", "cancel_reason"])
    audit.log(actor=actor, action="hr.contract_cancelled", obj=contract, data={"reason": reason.strip()})
    return contract


# ── F06 ───────────────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def sign_contract(*, actor, contract: Contract, signed_on: dt.date | None = None) -> Contract:
    """F06 — RG14 (visa), RG15 (blocking documents); in force at once if the start date has come."""
    from .documents import missing_required
    contract = _locked(contract)
    employee = contract.employee
    require_on(actor, perms.SIGN_CONTRACT, employee)
    if contract.status != C.DRAFT:
        raise InvalidTransition(contract.status, "sign")
    _validate(contract)
    foreign = employee.nationality.upper() != (employee.entity.country or "").upper()
    if (contract.contract_type.requires_visa or foreign and as_bool("contract.visa_for_foreigners",
                                                                    contract.entity_id)) and not contract.visa_date:
        raise ValidationError({"visa_date": [_("The contract must be stamped (visa) before it takes effect.")]})
    if as_bool("documents.block_on_missing", contract.entity_id):
        missing = [d for d in missing_required(employee, contract.contract_type) if d["blocking"]]
        if missing:
            raise ValidationError({"documents": [_("Missing required documents: %(l)s.") % {
                "l": ", ".join(d["name"] for d in missing)}]})
    contract.status, contract.signed_on = C.SIGNED, signed_on or timezone.localdate()
    save(contract, actor, ["status", "signed_on"])
    audit.log(actor=actor, action=events.CONTRACT_SIGNED, obj=contract)
    events.emit(events.CONTRACT_SIGNED, **events.contract_payload(contract, actor))
    if contract.starts_on <= timezone.localdate():
        activate_contract(contract=contract, actor=actor)
    return contract


def _primary_assignment(employee: Employee, *, unit_id, position_id, job_id, on: dt.date, movement_id=None) -> None:
    current = employee.assignments.filter(kind=JobAssignment.Kind.PRIMARY, ends_on__isnull=True).first()
    if current and (current.unit_id, current.position_id, current.job_id) == (unit_id, position_id, job_id):
        return
    if current:
        current.ends_on = max(current.starts_on, on - dt.timedelta(days=1))
        current.save(update_fields=["ends_on", "updated_at"])
    JobAssignment.objects.create(entity_id=employee.entity_id, employee=employee, unit_id=unit_id,
                                 position_id=position_id, job_id=job_id, starts_on=on, movement_id=movement_id)


def refresh_employee(employee: Employee, on: dt.date | None = None) -> Employee:
    """Status, unit and job of the employee from the contract in force (single source of truth)."""
    from ..selectors import contract_in_force
    on = on or timezone.localdate()
    contract = contract_in_force(employee, on)
    fields = []
    if contract and contract.status == C.ACTIVE:
        cond = conditions_on(contract, on)
        suspended = contract.suspensions.filter(status=ContractSuspension.Status.ACTIVE, starts_on__lte=on).exists()
        status = (Employee.Status.SUSPENDED if suspended else
                  Employee.Status.PROBATION if contract.probation_status == Contract.Probation.RUNNING
                  else Employee.Status.ACTIVE)
        values = {"status": status, "unit_id": cond["unit_id"], "job_id": cond["job_id"], "left_on": None}
        if employee.hired_on is None:
            values["hired_on"] = contract.starts_on
        if employee.seniority_from is None or employee.status == Employee.Status.LEFT:
            values["seniority_from"] = (employee.seniority_from if employee.seniority_from and
                                        as_bool("seniority.rehire_keeps", employee.entity_id) else contract.starts_on)
        for k, v in values.items():
            if getattr(employee, k) != v:
                setattr(employee, k, v)
                fields.append(k.removesuffix("_id"))
    if fields:
        employee.save(update_fields=[*fields, "updated_at"])
    return employee


@transaction.atomic
def activate_contract(*, contract: Contract, actor=None) -> Contract:
    """Signed → in force at the start date (scheduled job or at signature)."""
    contract = _locked(contract)
    if contract.status != C.SIGNED:
        raise InvalidTransition(contract.status, "activate")
    contract.status = C.ACTIVE
    contract.save(update_fields=["status", "updated_at"])
    employee = contract.employee
    _primary_assignment(employee, unit_id=contract.unit_id, position_id=contract.position_id, job_id=contract.job_id,
                        on=contract.starts_on)
    first = employee.status in (Employee.Status.DRAFT, Employee.Status.LEFT)
    refresh_employee(employee, on=max(timezone.localdate(), contract.starts_on))
    audit.log(actor=actor, action=events.CONTRACT_ACTIVATED, obj=contract)
    events.emit(events.CONTRACT_ACTIVATED, **events.contract_payload(contract, actor, first_contract=first))
    notify("N02", employee, title=_("Contract %(n)s is in force") % {"n": contract.number},
           recipients=managers_of(employee) | hr_officers_of(employee) | {employee.user_id or 0}, actor=actor)
    return contract


@transaction.atomic
def terminate_contract(*, contract: Contract, on: dt.date, note: str, actor=None) -> Contract:
    """In force → terminated (exit F13, end of fixed term, inter-entity transfer)."""
    contract = _locked(contract)
    if contract.status not in (C.SIGNED, C.ACTIVE):
        raise InvalidTransition(contract.status, "terminate")
    contract.status, contract.terminated_on, contract.termination_note = C.TERMINATED, on, note[:200]
    if contract.ends_on is None or contract.ends_on > on:
        contract.ends_on = on
    contract.save(update_fields=["status", "terminated_on", "termination_note", "ends_on", "updated_at"])
    contract.employee.assignments.filter(ends_on__isnull=True).update(ends_on=on)
    contract.suspensions.filter(status=ContractSuspension.Status.ACTIVE).update(status="ended", ended_on=on)
    audit.log(actor=actor, action=events.CONTRACT_TERMINATED, obj=contract, data={"on": str(on), "note": note})
    events.emit(events.CONTRACT_TERMINATED, **events.contract_payload(contract, actor))
    return contract


# ── F07 ───────────────────────────────────────────────────────────────────────────────────────
AMENDMENT_FIELDS = ("kind", "effective_on", "base_salary", "category", "step", "job", "unit", "position",
                    "weekly_hours", "ends_on", "note")


@transaction.atomic
def create_amendment(*, actor, contract: Contract, data: dict[str, Any], movement_id=None,
                     system: bool = False) -> tuple[ContractAmendment, list[str]]:
    """F07 — Draft amendment on a contract in force (RG11 for extensions, RG03, RG16)."""
    contract = _locked(contract)
    require_on(actor, perms.ADD_CONTRACT, contract.employee, system=system)
    if contract.status not in (C.SIGNED, C.ACTIVE):
        raise InvalidTransition(contract.status, "amend")
    unknown = sorted(set(data) - set(AMENDMENT_FIELDS) - {f"{f}_id" for f in AMENDMENT_FIELDS})
    if unknown:
        raise ValidationError({f: [_("This field cannot be set here.")] for f in unknown})
    seq = contract.amendments.count() + 1
    a = ContractAmendment(entity_id=contract.entity_id, contract=contract, number=f"{contract.number}-A{seq:02d}",
                          created_by=actor_or_none(actor), movement_id=movement_id, **data)
    a.full_clean()
    if a.effective_on < contract.starts_on or contract.ends_on and a.effective_on > contract.ends_on \
            and a.kind != ContractAmendment.Kind.EXTENSION:
        raise ValidationError({"effective_on": [_("The date must fall within the contract.")]})
    check_unit(contract.entity_id, a.unit_id)
    if a.kind == ContractAmendment.Kind.EXTENSION:
        if not a.ends_on or contract.ends_on and a.ends_on <= contract.ends_on:
            raise ValidationError({"ends_on": [_("Give a later end date.")]})
        check_fixed_term(contract, ends_on=a.ends_on)
    cond = conditions_on(contract, a.effective_on)
    warning = check_minimum(entity_id=contract.entity_id, agreement_id=contract.agreement_id,
                            category=a.category or cond["category"], step=a.step or cond["step"],
                            salary=a.base_salary if a.base_salary is not None else cond["base_salary"],
                            on=a.effective_on)
    a.retroactive = a.effective_on < timezone.localdate()    # RG16: the payroll reads `retroactive`
    if not as_bool("amendment.requires_approval", contract.entity_id) or system:
        a.status = A.APPROVED
    a.save()
    audit.log(actor=actor, action="hr.amendment_created", obj=a, data={"number": a.number, "kind": a.kind})
    return a, [warning] if warning else []


@transaction.atomic
def approve_amendment(*, actor, amendment: ContractAmendment) -> ContractAmendment:
    a = ContractAmendment.objects.select_for_update().get(pk=amendment.pk)
    require_on(actor, perms.APPROVE_AMENDMENT, a.contract.employee)
    if a.status != A.DRAFT:
        raise InvalidTransition(a.status, "approve")
    separation_of_duties(a.created_by_id, actor, "SoD1")
    a.status, a.approved_by = A.APPROVED, actor_or_none(actor)
    save(a, actor, ["status", "approved_by"])
    audit.log(actor=actor, action="hr.amendment_approved", obj=a)
    return a


@transaction.atomic
def sign_amendment(*, actor, amendment: ContractAmendment, signed_on: dt.date | None = None,
                   system: bool = False) -> ContractAmendment:
    a = ContractAmendment.objects.select_for_update().get(pk=amendment.pk)
    require_on(actor, perms.SIGN_CONTRACT, a.contract.employee, system=system)
    if a.status != A.APPROVED:
        raise InvalidTransition(a.status, "sign")
    a.status, a.signed_on = A.SIGNED, signed_on or timezone.localdate()
    save(a, actor, ["status", "signed_on"])
    if a.effective_on <= timezone.localdate():
        apply_amendment(amendment=a, actor=actor)
    return a


@transaction.atomic
def apply_amendment(*, amendment: ContractAmendment, actor=None) -> ContractAmendment:
    """Signed → applied at the effective date: the conditions in force change from that date."""
    a = ContractAmendment.objects.select_for_update().select_related("contract__employee").get(pk=amendment.pk)
    if a.status != A.SIGNED:
        raise InvalidTransition(a.status, "apply")
    a.status, a.applied_at = A.APPLIED, timezone.now()
    a.save(update_fields=["status", "applied_at", "updated_at"])
    contract = a.contract
    if a.kind == ContractAmendment.Kind.EXTENSION and a.ends_on:
        contract.ends_on = a.ends_on
        contract.save(update_fields=["ends_on", "updated_at"])
    if a.unit_id or a.job_id or a.position_id:
        cond = conditions_on(contract, a.effective_on)
        _primary_assignment(contract.employee, unit_id=cond["unit_id"], position_id=cond["position_id"],
                            job_id=cond["job_id"], on=a.effective_on, movement_id=a.movement_id)
    refresh_employee(contract.employee)
    audit.log(actor=actor, action=events.AMENDMENT_APPLIED, obj=a, data={"number": a.number})
    events.emit(events.AMENDMENT_APPLIED, **events.contract_payload(
        contract, actor, amendment_id=str(a.pk), kind=a.kind, effective_on=str(a.effective_on),
        retroactive=a.retroactive))
    notify("N03", contract.employee, title=_("Amendment %(n)s applied") % {"n": a.number},
           recipients=hr_officers_of(contract.employee) | {contract.employee.user_id or 0}, actor=actor)
    return a


@transaction.atomic
def cancel_amendment(*, actor, amendment: ContractAmendment) -> ContractAmendment:
    a = ContractAmendment.objects.select_for_update().get(pk=amendment.pk)
    require_on(actor, perms.ADD_CONTRACT, a.contract.employee)
    if a.status in (A.APPLIED, A.CANCELLED):
        raise InvalidTransition(a.status, "cancel")
    a.status = A.CANCELLED
    save(a, actor, ["status"])
    audit.log(actor=actor, action="hr.amendment_cancelled", obj=a)
    return a


# ── F08 ───────────────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def suspend_contract(*, actor, contract: Contract, reason: SuspensionReason, starts_on: dt.date,
                     planned_end: dt.date | None = None, note: str = "") -> ContractSuspension:
    contract = _locked(contract)
    require_on(actor, perms.ADD_CONTRACT, contract.employee)
    if contract.status != C.ACTIVE:
        raise InvalidTransition(contract.status, "suspend")
    if contract.suspensions.filter(status=ContractSuspension.Status.ACTIVE).exists():
        raise ValidationError({"__all__": [_("The contract is already suspended.")]})
    if planned_end and planned_end < starts_on:
        raise ValidationError({"planned_end": [_("The end is before the start.")]})
    if reason.entity_id != contract.entity_id:
        raise ValidationError({"reason": [_("Choose a value of this entity.")]})
    s = ContractSuspension.objects.create(entity_id=contract.entity_id, contract=contract, reason=reason,
                                          starts_on=starts_on, planned_end=planned_end, note=note,
                                          created_by=actor_or_none(actor))
    refresh_employee(contract.employee)
    audit.log(actor=actor, action=events.CONTRACT_SUSPENDED, obj=contract, data={"reason": reason.code})
    events.emit(events.CONTRACT_SUSPENDED, **events.contract_payload(
        contract, actor, reason=reason.code, starts_on_suspension=str(starts_on)))
    if contract.ends_on and planned_end and planned_end > contract.ends_on:   # RG18
        notify("N10", contract.employee, title=_("The fixed term ends during a suspension"),
               recipients=hr_officers_of(contract.employee), actor=actor)
    return s


@transaction.atomic
def resume_contract(*, actor, suspension: ContractSuspension, on: dt.date | None = None) -> ContractSuspension:
    s = ContractSuspension.objects.select_for_update().select_related("contract__employee").get(pk=suspension.pk)
    if actor is not None:
        require_on(actor, perms.ADD_CONTRACT, s.contract.employee)
    if s.status != ContractSuspension.Status.ACTIVE:
        raise InvalidTransition(s.status, "resume")
    s.status, s.ended_on = ContractSuspension.Status.ENDED, on or timezone.localdate()
    s.save(update_fields=["status", "ended_on", "updated_at"])
    refresh_employee(s.contract.employee)
    audit.log(actor=actor, action=events.CONTRACT_RESUMED, obj=s.contract)
    events.emit(events.CONTRACT_RESUMED, **events.contract_payload(s.contract, actor))
    return s


# ── F09 ───────────────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def confirm_probation(*, actor, contract: Contract, system: bool = False) -> Contract:
    contract = _locked(contract)
    require_on(actor, perms.ADD_CONTRACT, contract.employee, system=system)
    if contract.probation_status != Contract.Probation.RUNNING or contract.status != C.ACTIVE:
        raise InvalidTransition(contract.probation_status, "confirm_probation")
    contract.probation_status = Contract.Probation.CONFIRMED
    save(contract, actor, ["probation_status"])
    refresh_employee(contract.employee)
    audit.log(actor=actor, action=events.PROBATION_CONFIRMED, obj=contract, data={"automatic": system})
    events.emit(events.PROBATION_CONFIRMED, **events.contract_payload(contract, actor, automatic=system))
    return contract


@transaction.atomic
def renew_probation(*, actor, contract: Contract, new_end: dt.date) -> Contract:
    contract = _locked(contract)
    require_on(actor, perms.ADD_CONTRACT, contract.employee)
    if contract.probation_status != Contract.Probation.RUNNING:
        raise InvalidTransition(contract.probation_status, "renew_probation")
    if contract.probation_end and new_end <= contract.probation_end:
        raise ValidationError({"probation_end": [_("Give a later date.")]})
    check_probation(contract, end=new_end, renewal=True)
    contract.probation_end, contract.probation_renewals = new_end, contract.probation_renewals + 1
    save(contract, actor, ["probation_end", "probation_renewals"])
    audit.log(actor=actor, action=events.PROBATION_RENEWED, obj=contract, data={"until": str(new_end)})
    events.emit(events.PROBATION_RENEWED, **events.contract_payload(contract, actor))
    return contract


def break_probation_mark(contract: Contract) -> None:
    contract.probation_status = Contract.Probation.BROKEN
    contract.save(update_fields=["probation_status", "updated_at"])


@transaction.atomic
def renew_contract(*, actor, contract: Contract, starts_on: dt.date, ends_on: dt.date | None,
                   contract_type: ContractType | None = None) -> tuple[Contract, list[str]]:
    """S03 — a new contract copying the conditions in force (CDD renewal or conversion to CDI)."""
    cond = conditions_on(contract, starts_on - dt.timedelta(days=1))
    ctype = contract_type or contract.contract_type
    data = {"contract_type": ctype, "starts_on": starts_on, "ends_on": ends_on, "job_id": cond["job_id"],
            "unit_id": cond["unit_id"], "position_id": cond["position_id"], "work_location": contract.work_location,
            "agreement": contract.agreement, "category": cond["category"], "step": cond["step"],
            "base_salary": cond["base_salary"], "currency": contract.currency, "weekly_hours": cond["weekly_hours"],
            "clauses": contract.clauses, "probation_end": None}
    renewal_of = contract if ctype.pk == contract.contract_type_id else None
    new, warnings = create_contract(actor=actor, employee=contract.employee, data=data, renewal_of=renewal_of)
    if new.probation_end and renewal_of is not None:      # no new probation for a renewal
        new.probation_end, new.probation_status = None, Contract.Probation.NONE
        new.save(update_fields=["probation_end", "probation_status", "updated_at"])
    return new, warnings
