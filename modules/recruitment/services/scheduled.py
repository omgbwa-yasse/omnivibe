"""Daily task of module 34: offer expiry, interview reminders, stale applications, anonymisation (RG05)."""
from __future__ import annotations

import datetime as dt

from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.activation import exclude_disabled
from omni.core.models import Entity

from ..models import Application, Candidate, Interview, JobOffer, Opening
from ..settings import as_int
from . import candidates
from .common import notify, recruiters


def run_daily(on: dt.date | None = None) -> dict[str, int]:
    on = on or timezone.localdate()
    out = {"expired": 0, "reminders": 0, "stale": 0, "anonymized": 0}
    for entity in exclude_disabled(Entity.objects.all(), "recruitment", field="pk"):
        eid = entity.pk
        out["expired"] += JobOffer.objects.filter(entity_id=eid, status=JobOffer.Status.SENT,
                                                  respond_by__lt=on).update(status=JobOffer.Status.EXPIRED)
        tomorrow = on + dt.timedelta(days=1)
        for iv in Interview.objects.filter(entity_id=eid, status=Interview.Status.PLANNED, reminded=False,
                                           starts_at__date=tomorrow).select_related("application__candidate"):
            notify("N04", entity_id=eid, title=_("Interview tomorrow: %(c)s") % {
                "c": iv.application.candidate.full_name},
                recipients=set(iv.panelists.values_list("user_id", flat=True)), link="/recruitment")
            Interview.objects.filter(pk=iv.pk).update(reminded=True)
            out["reminders"] += 1
        if days := as_int("applications.stale_days", eid):
            limit = timezone.now() - dt.timedelta(days=days)
            for o in Opening.objects.filter(entity_id=eid, status__in=Opening.OPEN):
                n = o.applications.filter(status=Application.Status.OPEN, moved_at__lt=limit).count()
                if n:
                    notify("S16", entity_id=eid, title=_("%(n)s applications without move on %(o)s") % {
                        "n": n, "o": o.title}, recipients=recruiters(o), link=f"/recruitment/openings/{o.pk}")
                    out["stale"] += n
        months = as_int("retention.months", eid)
        limit = timezone.now() - dt.timedelta(days=round(months * 30.44))
        idle = Candidate.objects.filter(entity_id=eid, anonymized_at__isnull=True, employee__isnull=True).filter(
            Q(last_activity_at__lt=limit) | Q(last_activity_at__isnull=True, created_at__lt=limit)).exclude(
            applications__status__in=[Application.Status.OPEN, Application.Status.HIRED])
        for c in idle:
            if candidates.pool_consent_valid(c, on):
                continue
            candidates.anonymize(c)
            out["anonymized"] += 1
    return out
