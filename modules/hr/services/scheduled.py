"""F15, F16, F19 — scheduled work: dated transitions, alerts (RG27), proposed steps (RG28), anonymisation (RG32).

Every function is idempotent: running it twice the same day changes nothing more and sends no alert twice.
"""
from __future__ import annotations

import datetime as dt
import logging

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from ..models import (
    AlertSent,
    CareerMovement,
    ChecklistItem,
    Contract,
    ContractAmendment,
    ContractSuspension,
    Employee,
    EmployeeDocument,
    Exit,
    JobAssignment,
    PayGrade,
)
from ..settings import as_bool, as_int
from . import career, contract as contracts
from .common import hr_officers_of, managers_of, notify
from .employee import anonymize

logger = logging.getLogger("omni.hr")


def _once(entity_id: int, kind: str, object_id, key: str) -> bool:
    """RG27 — True the first time only."""
    try:
        with transaction.atomic():
            AlertSent.objects.create(entity_id=entity_id, kind=kind, object_id=str(object_id), key=key)
        return True
    except IntegrityError:
        return False


def _safe(label: str, fn, *args, **kwargs) -> bool:
    try:
        fn(*args, **kwargs)
        return True
    except Exception:  # noqa: BLE001 — one bad record never stops the nightly run
        logger.exception("hr scheduled %s failed", label)
        return False


def run_transitions(today: dt.date | None = None) -> dict[str, int]:
    """Dated transitions: contracts, amendments, movements, interims, suspensions, probations, exits."""
    today = today or timezone.localdate()
    n = {"contracts": 0, "amendments": 0, "movements": 0, "acting_ended": 0, "resumed": 0, "probations": 0,
         "exits": 0, "accounts": 0}
    for c in Contract.objects.filter(status=Contract.Status.SIGNED, starts_on__lte=today):
        n["contracts"] += _safe("activate", contracts.activate_contract, contract=c)
    for a in ContractAmendment.objects.filter(status=ContractAmendment.Status.SIGNED, effective_on__lte=today):
        n["amendments"] += _safe("amendment", contracts.apply_amendment, amendment=a)
    for m in CareerMovement.objects.filter(status=CareerMovement.Status.APPROVED, effective_on__lte=today):
        n["movements"] += _safe("movement", career.apply_movement, movement=m)
    for a in JobAssignment.objects.filter(kind=JobAssignment.Kind.ACTING, ends_on=today - dt.timedelta(days=1)):
        if _once(a.entity_id, "acting_end", a.pk, "end"):
            n["acting_ended"] += _safe("acting", career.end_acting, actor=None, assignment=a, on=a.ends_on)
    for s in ContractSuspension.objects.filter(status=ContractSuspension.Status.ACTIVE, planned_end__lt=today):
        n["resumed"] += _safe("resume", contracts.resume_contract, actor=None, suspension=s, on=s.planned_end)
    for c in Contract.objects.filter(status=Contract.Status.ACTIVE, probation_status=Contract.Probation.RUNNING,
                                     probation_end__lt=today):
        if as_bool("probation.auto_confirm", c.entity_id):                                 # RG19
            n["probations"] += _safe("probation", contracts.confirm_probation, actor=None, contract=c, system=True)
    for ex in Exit.objects.filter(status=Exit.Status.APPROVED, effective_on__lte=today):
        n["exits"] += _safe("exit", career.confirm_exit, exit=ex)
    for e in Employee.objects.filter(status=Employee.Status.LEFT, user__is_active=True, left_on__isnull=False):
        if e.left_on + dt.timedelta(days=as_int("exit.account_disable_days", e.entity_id)) <= today:
            get_user_model().objects.filter(pk=e.user_id).update(is_active=False)
            n["accounts"] += 1
    return n


def run_alerts(today: dt.date | None = None) -> int:
    """N04, N06, N10, N11, N12 — once per object and threshold."""
    today = today or timezone.localdate()
    sent = 0
    for c in Contract.objects.filter(status=Contract.Status.ACTIVE, probation_status=Contract.Probation.RUNNING,
                                     probation_end__isnull=False).select_related("employee"):
        if c.probation_end - dt.timedelta(days=as_int("alerts.probation_days", c.entity_id)) <= today \
                and _once(c.entity_id, "N04", c.pk, str(c.probation_end)):
            notify("N04", c.employee, title=_("Probation of %(n)s ends on %(d)s") % {
                "n": c.employee.full_name, "d": c.probation_end.strftime("%d/%m/%Y")},
                recipients=managers_of(c.employee) | hr_officers_of(c.employee))
            sent += 1
    for c in Contract.objects.filter(status=Contract.Status.ACTIVE, ends_on__isnull=False,
                                     contract_type__kind__in=["fixed_term", "temporary", "apprenticeship",
                                                              "internship"]).select_related("employee"):
        if c.ends_on - dt.timedelta(days=as_int("alerts.fixed_term_days", c.entity_id)) > today:
            continue
        key = str(c.ends_on)
        if as_bool("alerts.fixed_term_repeat", c.entity_id):
            key += f"-w{today.isocalendar().week}"
        if _once(c.entity_id, "N10", c.pk, key):
            notify("N10", c.employee, title=_("Contract %(c)s of %(n)s ends on %(d)s") % {
                "c": c.number, "n": c.employee.full_name, "d": c.ends_on.strftime("%d/%m/%Y")},
                recipients=managers_of(c.employee) | hr_officers_of(c.employee))
            sent += 1
    for d in EmployeeDocument.objects.filter(status=EmployeeDocument.Status.VALID, expires_on__isnull=False,
                                             employee__status__in=["probation", "active", "suspended"]) \
            .select_related("employee", "document_type"):
        soon = d.expires_on - dt.timedelta(days=as_int("alerts.document_days", d.entity_id))
        key = "expired" if d.expires_on < today else "soon" if soon <= today else ""
        if key and _once(d.entity_id, "N11", d.pk, key):
            notify("N11", d.employee, title=_("%(t)s of %(n)s expires on %(d)s") % {
                "t": d.document_type.name, "n": d.employee.full_name, "d": d.expires_on.strftime("%d/%m/%Y")},
                recipients=hr_officers_of(d.employee, "hr.manage_documents") | {d.employee.user_id or 0})
            sent += 1
    for s in ContractSuspension.objects.filter(status=ContractSuspension.Status.ACTIVE, planned_end__isnull=False,
                                               planned_end__lte=today + dt.timedelta(days=3)) \
            .select_related("contract__employee"):
        if _once(s.entity_id, "N12", s.pk, str(s.planned_end)):
            notify("N12", s.contract.employee, title=_("Suspension of %(n)s ends on %(d)s") % {
                "n": s.contract.employee.full_name, "d": s.planned_end.strftime("%d/%m/%Y")},
                recipients=hr_officers_of(s.contract.employee) | managers_of(s.contract.employee))
            sent += 1
    for item in ChecklistItem.objects.filter(code="social_declaration", done_on__isnull=True,
                                             run__status="open").select_related("run__employee"):
        employee = item.run.employee
        limit = item.run.reference_date + dt.timedelta(days=as_int("hire.declaration_days", employee.entity_id))
        if limit < today and (today - limit).days % 3 == 0 and _once(employee.entity_id, "N06", item.pk, str(today)):
            notify("N06", employee, title=_("Hiring of %(n)s not yet declared (deadline %(d)s)") % {
                "n": employee.full_name, "d": limit.strftime("%d/%m/%Y")}, recipients=hr_officers_of(employee))
            sent += 1
    return sent


def propose_steps(today: dt.date | None = None) -> int:
    """F16 / RG28 — a draft step change for every contract whose time in the step is reached. Never applied."""
    today = today or timezone.localdate()
    made = 0
    for c in Contract.objects.filter(status=Contract.Status.ACTIVE, agreement__isnull=False).select_related(
            "employee"):
        from ..selectors import conditions_on
        cond = conditions_on(c, today)
        grade = (PayGrade.objects.filter(agreement_id=c.agreement_id, category=cond["category"], step=cond["step"],
                                         effective_from__lte=today).order_by("-effective_from").first())
        if not grade or not grade.next_step or not grade.next_step_after_months:
            continue
        since = (c.amendments.filter(status="applied", step=cond["step"]).order_by("-effective_on")
                 .values_list("effective_on", flat=True).first() or c.starts_on)
        if contracts.months_between(since, today) < grade.next_step_after_months:
            continue
        pending = c.employee.movements.filter(kind=CareerMovement.Kind.STEP_CHANGE, step=grade.next_step,
                                              status__in=["draft", "submitted", "approved"]).exists()
        if pending:
            continue
        CareerMovement.objects.create(entity_id=c.entity_id, employee=c.employee, kind=CareerMovement.Kind.STEP_CHANGE,
                                      status=CareerMovement.Status.SUBMITTED, effective_on=today.replace(day=1),
                                      step=grade.next_step, reason=_("Seniority in the step"), system_proposal=True)
        made += 1
    return made


def run_privacy(today: dt.date | None = None) -> int:
    """RG32 — anonymise former employees after P17 years; full anonymisation after P18 years."""
    today = today or timezone.localdate()
    done = 0
    for e in Employee.objects.filter(status=Employee.Status.LEFT, left_on__isnull=False):
        years = (today - e.left_on).days // 365
        full = years >= as_int("privacy.register_keep_years", e.entity_id)
        if full and not e.last_name.startswith("ANONYME") or (
                years >= as_int("privacy.anonymize_after_years", e.entity_id) and not e.anonymized_at):
            done += _safe("anonymize", anonymize, employee=e, full=full)
    return done
