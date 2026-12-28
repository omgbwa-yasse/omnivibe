"""Chemicals register.

RG01 — pictograms are GHS01 to GHS09 only.
RG02 — a safety data sheet older than P01 years (3) is to review; a product without one is flagged.
RG03 — a CMR product exposes employees only with the protection written; exposures of a CMR are kept 40 years
       (never deleted: the record is closed with an end date).
RG04 — a withdrawn product ends its open exposures that day.
"""
from __future__ import annotations

import datetime as dt
import re

from django.db.models.signals import pre_delete, pre_save
from django.dispatch import receiver
from django.utils import timezone

from omni.core.settings import get_setting
from omni.sector import RuleError, transition

from .models import Chemical, Exposure

GHS = re.compile(r"^GHS0[1-9]$")


def _years(entity_id) -> int:
    try:
        return int(get_setting("ohs_chemicals", "sds_max_years", entity=entity_id) or 3)
    except Exception:  # noqa: BLE001
        return 3


@receiver(pre_save, sender=Chemical)
def _check_chemical(sender, instance: Chemical, **_):
    codes = [c.strip().upper() for c in instance.pictograms.split(",") if c.strip()]
    if any(not GHS.match(c) for c in codes):
        raise RuleError("RG01", "Pictograms are GHS01 to GHS09.", "pictograms")
    instance.pictograms = ",".join(codes)


@receiver(pre_save, sender=Exposure)
def _check_exposure(sender, instance: Exposure, **_):
    if instance.chemical.cmr and not instance.protection.strip():
        raise RuleError("RG03", "A CMR product: write the protection worn.", "protection")
    if instance.ended_on and instance.ended_on < instance.started_on:
        raise RuleError("RG03", "The end is before the start.", "ended_on")


@receiver(pre_delete, sender=Exposure)
def _keep_cmr(sender, instance: Exposure, **_):
    if instance.chemical.cmr:
        raise RuleError("RG03", "Exposure to a CMR product is kept: close it with an end date.")


def sds_status(c: Chemical, today=None) -> str:
    today = today or timezone.localdate()
    if not c.sds_date:
        return "missing"
    limit = c.sds_date.replace(year=c.sds_date.year + _years(c.entity_id)) if not (
        c.sds_date.month == 2 and c.sds_date.day == 29) else dt.date(c.sds_date.year + _years(c.entity_id), 2, 28)
    return "to_review" if limit < today else "ok"


def review_sds(c: Chemical, *, actor=None, sds_date=None, **_):
    if not sds_date:
        raise RuleError("RG02", "Give the date of the new safety data sheet.", "sds_date")
    d = dt.date.fromisoformat(str(sds_date))
    if d > timezone.localdate():
        raise RuleError("RG02", "The date cannot be in the future.", "sds_date")
    c.sds_date = d
    c.save()
    return c


def withdraw(c: Chemical, *, actor=None, **_):
    transition(c, Chemical.State.WITHDRAWN, allowed=(Chemical.State.ACTIVE,), action="withdraw")
    c.save()
    for e in c.exposures.filter(ended_on__isnull=True):
        e.ended_on = timezone.localdate()
        e.save()
    return c
