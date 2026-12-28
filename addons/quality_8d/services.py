"""8D (Ford Global 8D, as commonly used).

RG01 — one 8D per non-conformity, opened on an NC still open; the steps follow D1 → D8 in order (`advance`),
       each needs its content: D1 a team (leader + at least one member), D2 the description, D3 containment,
       D4 root cause and escape point, D5 at least one corrective action of module quality on the NC,
       D6 all those actions done or verified, D7 prevention, D8 lessons learnt.
RG02 — passing D4 writes the root cause into the NC (native `update_analysis`, analysis method "other"
       if none), and D3 the containment into its "correction" field; the NC remains the reference.
RG03 — D5/D6 use the native actions of module quality (`create_action` with the NC): the 8D adds none of its own.
RG04 — only the leader or a quality manager (quality.manage) moves the 8D forward.
"""
from __future__ import annotations

from django.db.models.signals import pre_save
from django.dispatch import receiver
from django.utils import timezone

from omni.core.permissions import has_perm
from omni.sector import RuleError, assign_number, emit

from .models import STEPS, Report

ORDER = [s for s, _l in STEPS]


@receiver(pre_save, sender=Report)
def _check(sender, instance: Report, **_):
    if instance.pk:
        return
    if instance.nonconformity.status in ("closed", "cancelled"):
        raise RuleError("RG01", "The non-conformity is closed.", "nonconformity")
    if instance.nonconformity.entity_id != instance.entity_id:
        raise RuleError("RG01", "Choose a non-conformity of the entity.", "nonconformity")
    assign_number(instance, name="quality_8d.report", pattern="8D-{YYYY}-{SEQ:3}")


def _actions(r: Report):
    from modules.quality.models import Action
    return Action.objects.filter(nonconformity=r.nonconformity).exclude(status="cancelled")


def _missing(r: Report) -> str:
    s = r.step
    if s == "D1" and not r.team.exclude(pk=r.leader_id).exists():
        return "Name at least one team member besides the leader."
    if s == "D2" and not r.d2_what.strip():
        return "Describe the problem."
    if s == "D3" and not r.d3_containment.strip():
        return "Describe the containment actions."
    if s == "D4" and not (r.d4_root_cause.strip() and r.d4_escape_point.strip()):
        return "Give the root cause and why it was not detected."
    if s == "D5" and not _actions(r).exists():
        return "Plan at least one corrective action on the non-conformity."
    if s == "D6" and _actions(r).exclude(status__in=("done", "verified")).exists():
        return "Every corrective action must be done."
    if s == "D7" and not r.d7_prevention.strip():
        return "Describe the prevention."
    if s == "D8" and not r.d8_lessons.strip():
        return "Write the lessons learnt."
    return ""


def advance(r: Report, *, actor=None, **_):
    if actor is not None and actor.pk != r.leader_id and not has_perm(actor, "quality.manage", entity_id=r.entity_id):
        raise RuleError("RG04", "Only the team leader or a quality manager moves the 8D forward.")
    if r.step == "done":
        raise RuleError("RG01", "The 8D is completed.")
    why = _missing(r)
    if why:
        raise RuleError("RG01", why, r.step)
    nc = r.nonconformity
    if r.step in ("D3", "D4") and nc.status not in ("closed", "cancelled"):
        from modules.quality.services.nonconformities import update_analysis
        changes = {"correction": r.d3_containment} if r.step == "D3" else {
            "root_cause": r.d4_root_cause, **({"analysis_method": "other"} if not nc.analysis_method or
                                               nc.analysis_method == "none" else {})}
        try:
            update_analysis(actor=actor or r.leader, nc=nc, changes=changes)
        except Exception as e:  # noqa: BLE001 — the NC refuses (rights, status): the 8D says why
            raise RuleError("RG02", f"The non-conformity could not be updated: {e}") from e
    r.step = ORDER[ORDER.index(r.step) + 1]
    if r.step == "done":
        r.closed_at = timezone.now()
        emit("quality_8d.completed", r, nonconformity=nc.number)
    r.save()
    return r
