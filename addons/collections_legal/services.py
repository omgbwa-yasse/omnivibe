"""Legal recovery.

RG01 — a legal case follows the hand-over of the collection case to litigation (module collections, status
       legal): it is opened by itself on the event collections.case_escalated, with the overdue amount claimed;
       the claimed amount is > 0 and not above the balance of the case; one legal case per case.
RG02 — stages go forward only: notice → injunction → bailiff → judgment → enforcement → closed (a stage can be
       skipped, never gone back to); the injunction comes at least P01 days (8) after the notice.
RG03 — fees and recoveries are recorded as events; the total recovered never goes above the claimed amount plus fees.
RG04 — closing needs an outcome; it raises collections_legal.closed with the recovered total.
"""
from __future__ import annotations

import datetime as dt

from django.db.models.signals import pre_save
from django.dispatch import receiver
from django.utils import timezone

from omni.core.settings import get_setting
from omni.sector import D, RuleError, assign_number, emit

from .models import Event, LegalCase

L = LegalCase.Stage
ORDER = [L.NOTICE, L.INJUNCTION, L.BAILIFF, L.JUDGMENT, L.ENFORCEMENT, L.CLOSED]


def _days(entity_id) -> int:
    try:
        return int(get_setting("collections_legal", "notice_days", entity=entity_id) or 8)
    except Exception:  # noqa: BLE001
        return 8


@receiver(pre_save, sender=LegalCase)
def _check(sender, instance: LegalCase, **_):
    if instance.pk:
        return
    if instance.case.status != "legal":
        raise RuleError("RG01", "Hand the collection case over to litigation first.", "case")
    if instance.claimed <= 0 or (instance.case.balance and instance.claimed > instance.case.balance):
        raise RuleError("RG01", "The amount claimed is above zero and not above the balance of the case.", "claimed")
    instance.notice_on = instance.stage_on = timezone.localdate()


def advance(lc: LegalCase, *, actor=None, stage: str = "", note: str = "", outcome: str = "", **_):
    if stage not in ORDER or ORDER.index(stage) <= ORDER.index(lc.stage):
        raise RuleError("RG02", "Choose a later stage.", "stage")
    today = timezone.localdate()
    if stage == L.INJUNCTION and lc.notice_on and today < lc.notice_on + dt.timedelta(days=_days(lc.entity_id)):
        raise RuleError("RG02", "The injunction comes after the delay given by the formal notice.")
    if stage == L.CLOSED and not outcome.strip():
        raise RuleError("RG04", "Write the outcome of the case.", "outcome")
    if not lc.number:
        assign_number(lc, name="collections_legal.case", pattern="CTX-{YYYY}-{SEQ:4}")
    lc.stage, lc.stage_on = stage, today
    if outcome:
        lc.outcome = outcome[:300]
    lc.save()
    Event.objects.create(entity_id=lc.entity_id, legal_case=lc, date=today, stage=stage, note=(note or stage)[:300])
    if stage == L.CLOSED:
        emit("collections_legal.closed", lc, recovered=str(lc.recovered))
    return lc


def record(lc: LegalCase, *, actor=None, fee=0, recovered=0, note: str = "", **_):
    if lc.stage == L.CLOSED:
        raise RuleError("RG03", "The case is closed.")
    f, r = D(fee), D(recovered)
    if f < 0 or r < 0 or (f == 0 and r == 0):
        raise RuleError("RG03", "Give a fee or an amount recovered.")
    if lc.recovered + r > lc.claimed + lc.fees + f:
        raise RuleError("RG03", "The recovered total cannot go above the claim and the fees.", "recovered")
    lc.fees += f
    lc.recovered += r
    lc.save()
    Event.objects.create(entity_id=lc.entity_id, legal_case=lc, date=timezone.localdate(), stage=lc.stage,
                         note=note[:300] or "Frais / encaissement", fee=f, recovered=r)
    return lc


def on_escalated(event, payload):
    from modules.collections.models import Case
    case = Case.objects.filter(pk=payload.get("case_id")).first()
    if case is None or LegalCase.objects.filter(case=case).exists():
        return
    claimed = D(payload.get("overdue") or case.overdue) or case.balance
    LegalCase.objects.create(entity_id=case.entity_id, case=case, claimed=min(claimed, case.balance or claimed))
