"""Corporate secretariat (OHADA Uniform Act on commercial companies, as configured).

RG01 — a general meeting is convened at least P01 days (15) before its date; a board P02 days (3).
RG02 — quorum: ordinary GM ¼ of the shares on first notice, extraordinary GM ½, board ½ of the directors in office;
       below it, the meeting is held but no resolution is adopted.
RG03 — a resolution is adopted by the majority of the votes cast (ordinary GM, board) or ⅔ (extraordinary GM);
       abstentions are not votes cast.
RG04 — register: an issue credits, a cancellation debits, a transfer moves shares; a holder never goes below 0;
       every movement is numbered (MVT-YYYY-NNNN) and the register is rebuilt from the movements.
RG05 — minutes are signed once the meeting is held; then the meeting is frozen.
"""
from __future__ import annotations

import datetime as dt
from decimal import Decimal


from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from omni.core.settings import get_setting
from omni.sector import RuleError, assign_number, transition

from .models import Holder, Meeting, Movement, Office, Resolution

M = Meeting.State
QUORUM = {"ago": Decimal("0.25"), "age": Decimal("0.5"), "board": Decimal("0.5")}
MAJORITY = {"ago": Decimal("0.5"), "age": Decimal("2") / 3, "board": Decimal("0.5")}


def _days(entity_id, key, default):
    try:
        return int(get_setting("legal_corporate", key, entity=entity_id) or default)
    except Exception:  # noqa: BLE001
        return default


@receiver(pre_save, sender=Meeting)
def _check_meeting(sender, instance: Meeting, **_):
    if instance.pk:
        return
    need = _days(instance.entity_id, "board_notice_days", 3) if instance.body == "board" else \
        _days(instance.entity_id, "gm_notice_days", 15)
    if instance.date < instance.convened_on + dt.timedelta(days=need):
        raise RuleError("RG01", f"The meeting must be convened at least {need} days before.", "date")
    assign_number(instance, name="legal_corporate.meeting", pattern="AS-{YYYY}-{SEQ:3}")


def total_shares(entity_id: int) -> int:
    return sum(Holder.objects.filter(entity_id=entity_id).values_list("shares", flat=True))


def directors(entity_id: int, on: dt.date) -> int:
    return Office.objects.filter(entity_id=entity_id, body="board", starts_on__lte=on).exclude(
        ends_on__lt=on).count()


def hold(m: Meeting, *, actor=None, present_shares=0, present_members=0, **_):
    if m.body == "board":
        base, present = directors(m.entity_id, m.date), int(present_members or 0)
    else:
        base, present = total_shares(m.entity_id), int(present_shares or 0)
    if present < 0 or present > base:
        raise RuleError("RG02", "The attendance cannot be above the total.", "present_shares")
    transition(m, M.HELD, allowed=(M.CONVENED,), action="hold")
    m.present_shares, m.present_members = (0, present) if m.body == "board" else (present, 0)
    m.quorum_reached = bool(base) and Decimal(present) >= QUORUM[m.body] * base
    m.save()
    return m


@receiver(pre_save, sender=Resolution)
def _vote(sender, instance: Resolution, **_):
    m = instance.meeting
    if m.state != M.HELD:
        raise RuleError("RG05", "Votes are recorded on a held meeting, before the minutes.")
    cast = instance.votes_for + instance.votes_against
    instance.adopted = m.quorum_reached and cast > 0 and Decimal(instance.votes_for) > MAJORITY[m.body] * cast \
        if m.body != "age" else m.quorum_reached and cast > 0 and Decimal(instance.votes_for) >= MAJORITY["age"] * cast


def sign_minutes(m: Meeting, *, actor=None, minutes: str = "", **_):
    if not minutes.strip():
        raise RuleError("RG05", "Write the minutes.", "minutes")
    transition(m, M.MINUTES, allowed=(M.HELD,), action="sign_minutes")
    m.minutes = minutes
    m.save()
    return m


def cancel(m: Meeting, *, actor=None, **_):
    transition(m, M.CANCELLED, allowed=(M.CONVENED,), action="cancel")
    m.save()
    return m


def rebuild(entity_id: int) -> None:
    balances: dict[int, int] = {}
    for mv in Movement.objects.filter(entity_id=entity_id).order_by("date", "id"):
        if mv.from_holder_id:
            balances[mv.from_holder_id] = balances.get(mv.from_holder_id, 0) - mv.shares
        if mv.to_holder_id:
            balances[mv.to_holder_id] = balances.get(mv.to_holder_id, 0) + mv.shares
    for h in Holder.objects.filter(entity_id=entity_id):
        Holder.objects.filter(pk=h.pk).update(shares=balances.get(h.pk, 0))


@receiver(pre_save, sender=Movement)
def _check_movement(sender, instance: Movement, **_):
    k = instance.kind
    if instance.shares <= 0:
        raise RuleError("RG04", "Give a number of shares.", "shares")
    if (k == "issue" and (not instance.to_holder_id or instance.from_holder_id)) or \
            (k == "cancel" and (not instance.from_holder_id or instance.to_holder_id)) or \
            (k == "transfer" and (not instance.from_holder_id or not instance.to_holder_id
                                  or instance.from_holder_id == instance.to_holder_id)):
        raise RuleError("RG04", "An issue has a recipient, a cancellation a holder, a transfer both.")
    if instance.from_holder_id and not instance.pk:
        if Holder.objects.get(pk=instance.from_holder_id).shares < instance.shares:
            raise RuleError("RG04", "The holder does not have that many shares.", "shares")
    assign_number(instance, name="legal_corporate.movement", pattern="MVT-{YYYY}-{SEQ:4}")


@receiver(post_save, sender=Movement)
def _after_movement(sender, instance: Movement, **_):
    rebuild(instance.entity_id)
