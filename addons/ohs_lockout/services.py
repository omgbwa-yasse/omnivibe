"""Lockout / tagout.

RG01 — isolate, then check: the person who checks the absence of energy is not the one who isolated.
RG02 — a padlock is placed only on an isolated or checked lockout, one per worker; a padlock is removed by its holder
       (or a manager) and never put back.
RG03 — the release needs every padlock removed.
"""
from __future__ import annotations

from django.db.models.signals import pre_save
from django.dispatch import receiver
from django.utils import timezone

from omni.sector import RuleError, assign_number, emit, transition

from .models import Lock, Lockout

L = Lockout.State


def _user(actor):
    return actor if getattr(actor, "pk", None) else None


def isolate(lo: Lockout, *, actor=None, **_):
    transition(lo, L.ISOLATED, allowed=(L.REQUESTED,), action="isolate")
    if not lo.number:
        assign_number(lo, name="ohs_lockout.lockout", pattern="CONS-{YYYY}-{SEQ:4}")
    lo.isolated_by, lo.isolated_at = _user(actor), timezone.now()
    lo.save()
    return lo


def verify(lo: Lockout, *, actor=None, **_):
    if lo.isolated_by_id and getattr(actor, "pk", None) == lo.isolated_by_id:
        raise RuleError("RG01", "Another person checks the absence of energy.")
    transition(lo, L.VERIFIED, allowed=(L.ISOLATED,), action="verify")
    lo.verified_by, lo.verified_at = _user(actor), timezone.now()
    lo.save()
    emit("ohs_lockout.verified", lo)
    return lo


def release(lo: Lockout, *, actor=None, **_):
    if lo.locks.filter(removed_at__isnull=True).exists():
        raise RuleError("RG03", "Every padlock must be removed before the release.")
    transition(lo, L.RELEASED, allowed=(L.ISOLATED, L.VERIFIED), action="release")
    lo.released_at = timezone.now()
    lo.save()
    emit("ohs_lockout.released", lo)
    return lo


@receiver(pre_save, sender=Lock)
def _check_lock(sender, instance: Lock, **_):
    if instance.pk:
        return
    if instance.lockout.state not in (L.ISOLATED, L.VERIFIED):
        raise RuleError("RG02", "Padlocks are placed once the energies are isolated.")
    if Lock.objects.filter(lockout=instance.lockout, holder=instance.holder, removed_at__isnull=True).exists():
        raise RuleError("RG02", "This worker already has a padlock on it.")


def remove(lock: Lock, *, actor=None, **_):
    if lock.removed_at:
        raise RuleError("RG02", "This padlock is already removed.")
    holder_user = lock.holder.user_id
    from omni.core.permissions import has_perm
    if holder_user and getattr(actor, "pk", None) != holder_user and not has_perm(
            actor, "ohs_lockout.manage", entity_id=lock.entity_id):
        raise RuleError("RG02", "Only its holder removes a padlock.")
    lock.removed_at = timezone.now()
    lock.save()
    return lock
