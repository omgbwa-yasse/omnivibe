"""Service contracts.

RG01 — an intervention is covered when the customer has an active contract on its date, covering its site (no site
       listed = all the customer's sites), with included hours left; the coverage is computed when the intervention
       is requested and shown to the person who validates it (who then leaves it "not billable").
RG02 — at closing, the work time (work_minutes) of a covered intervention is counted on the contract; a covered
       intervention that was invoiced anyway is flagged (field_service_contracts.invoiced_covered).
RG03 — a contract past its end date, or with no hour left, ends (daily task); ends_on ≥ starts_on.
"""
from __future__ import annotations

from decimal import Decimal

from django.db.models.signals import pre_save
from django.dispatch import receiver
from django.utils import timezone

from omni.sector import RuleError, assign_number, emit

from .models import Contract, Coverage

C = Contract.State


@receiver(pre_save, sender=Contract)
def _check(sender, instance: Contract, **_):
    if instance.ends_on < instance.starts_on:
        raise RuleError("RG03", "The end is before the start.", "ends_on")
    if not instance.number:
        assign_number(instance, name="field_service_contracts.contract", pattern="CS-{YYYY}-{SEQ:4}")


def contract_for(intervention):
    on = (intervention.scheduled_start or timezone.now())
    on = on.date() if hasattr(on, "date") else on
    for c in Contract.objects.filter(entity_id=intervention.entity_id, customer_id=intervention.customer_id,
                                     state=C.ACTIVE, starts_on__lte=on, ends_on__gte=on):
        if not c.sites.exists() or c.sites.filter(pk=intervention.site_id).exists():
            return c
    return None


def cover(intervention) -> Coverage:
    c = contract_for(intervention)
    if c is None:
        covered, reason = False, "Pas de contrat actif pour ce client et ce site"
    elif c.included_hours and c.used_hours >= c.included_hours:
        covered, reason = False, f"Heures du contrat {c.number} épuisées"
    else:
        covered, reason = True, f"Contrat {c.number}"
    cov, _ = Coverage.objects.update_or_create(intervention=intervention, defaults={
        "entity_id": intervention.entity_id, "contract": c, "covered": covered, "reason": reason})
    return cov


def _intervention(payload):
    from modules.field_service.models import Intervention
    return Intervention.objects.filter(pk=payload.get("id")).first()


def on_requested(event, payload):
    i = _intervention(payload)
    if i is not None:
        cover(i)


def on_closed(event, payload):
    i = _intervention(payload)
    if i is None:
        return
    cov = Coverage.objects.filter(intervention=i).select_related("contract").first() or cover(i)
    if not cov.covered or cov.contract is None:
        return
    hours = (Decimal(i.work_minutes or 0) / 60).quantize(Decimal("0.01"))
    cov.hours = hours
    cov.invoiced_although_covered = bool(i.billable or i.invoice_ref)
    cov.save()
    c = cov.contract
    c.used_hours += hours
    c.save()
    if cov.invoiced_although_covered:
        emit("field_service_contracts.invoiced_covered", cov, intervention=i.number)


def end_due(today=None) -> int:
    today = today or timezone.localdate()
    n = 0
    for c in Contract.objects.filter(state=C.ACTIVE):
        if c.ends_on < today or (c.included_hours and c.used_hours >= c.included_hours):
            c.state = C.ENDED
            c.save()
            n += 1
    return n


def recompute(cov: Coverage, *, actor=None, **_):
    return cover(cov.intervention)
