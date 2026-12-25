"""Daily task of module 129: qualification notices and expiries (F09), evaluation reminders (N04),
session reminders (N02) and minimum participants alert (N07)."""
from __future__ import annotations

import datetime as dt

from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.activation import exclude_disabled
from omni.core.models import Entity

from ..models import Evaluation, Session
from ..settings import as_int
from . import qualifications
from .common import managers, notify, officers


def run_daily(on: dt.date | None = None) -> dict[str, int]:
    on = on or timezone.localdate()
    out = {"qualifications": 0, "evaluations": 0, "sessions": 0}
    for entity in exclude_disabled(Entity.objects.all(), "training", field="pk"):
        eid = entity.pk
        out["qualifications"] += qualifications.run(eid, on)
        for ev in Evaluation.objects.filter(entity_id=eid, submitted_at__isnull=True, reminded=False,
                                            due_on__lte=on).select_related("enrollment__employee",
                                                                           "enrollment__session__course"):
            e = ev.enrollment.employee
            to = {e.user_id} if ev.kind == "reaction" else managers(e)
            notify("N04", entity_id=eid, recipients=to, link="/training",
                   title=_("Evaluation to fill in: %(c)s") % {"c": ev.enrollment.session.course.name})
            ev.reminded = True
            ev.save(update_fields=["reminded"])
            out["evaluations"] += 1
        remind = on + dt.timedelta(days=as_int("session.reminder_days", eid))
        for s in Session.objects.filter(entity_id=eid, status="confirmed", reminded=False, starts_on__lte=remind,
                                        starts_on__gte=on).select_related("course"):
            for en in s.enrollments.filter(status="registered").select_related("employee"):
                notify("N02", entity_id=eid, recipients={en.employee.user_id}, link="/training",
                       title=_("Reminder: %(c)s starts on %(d)s") % {"c": s.course.name,
                                                                      "d": f"{s.starts_on:%d/%m/%Y}"})
            s.reminded = True
            s.save(update_fields=["reminded"])
            out["sessions"] += 1
        limit = on + dt.timedelta(days=as_int("session.min_participants_notice_days", eid))
        for s in Session.objects.filter(entity_id=eid, status__in=("open", "confirmed"), starts_on=limit,
                                        capacity_min__gt=0).select_related("course"):
            if s.enrollments.filter(status="registered").count() < s.capacity_min:
                notify("N07", entity_id=eid, recipients=officers(eid), link=f"/training/sessions?id={s.pk}",
                       title=_("Session %(n)s below its minimum of participants") % {"n": s.number})
                out["sessions"] += 1
    return out
