"""Daily task of module 128 (ohs_daily): N03 declarations, N04 risk reviews, N05 PPE, N06 actions, expiry."""
from __future__ import annotations

import datetime as dt

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.activation import is_enabled
from omni.core.models import Entity

from .. import models as m
from ..settings import as_int
from . import actions, permits, ppe, risks
from .common import managers, notify


def run_daily(entity_id: int | None = None) -> dict:
    out = {"declarations": 0, "reviews": 0, "ppe": 0, "actions": 0, "permits_expired": 0}
    ids = [entity_id] if entity_id else list(Entity.objects.values_list("pk", flat=True))
    for eid in ids:
        if not is_enabled("ohs", eid):
            continue
        with transaction.atomic():
            _entity(eid, out)
    return out


def _entity(eid: int, out: dict) -> None:
    team = managers(eid)
    soon = timezone.now() + dt.timedelta(hours=24)
    for i in m.Incident.objects.filter(entity_id=eid, declared_on__isnull=True, declaration_due__lte=soon).exclude(
            status="dismissed"):
        late = i.declaration_due < timezone.now()
        notify("N03", entity_id=eid, recipients=team, link=f"/ohs/incidents/{i.pk}",
               title=(_("Accident %(n)s: declaration overdue") if late else
                      _("Accident %(n)s: declare within 24 hours")) % {"n": i.number})
        out["declarations"] += 1
    due = risks.reviews_due(eid)
    if due:
        notify("N04", entity_id=eid, recipients=team, link="/ohs/risks",
               title=_("%(n)s hazards to reassess") % {"n": len(due)})
        out["reviews"] += len(due)
    renew = ppe.renewals_due(eid, as_int("ppe.notice_days", eid))
    if renew:
        notify("N05", entity_id=eid, recipients=team, link="/ohs/ppe",
               title=_("%(n)s protective equipment to renew") % {"n": len(renew)})
        out["ppe"] += len(renew)
    for a in actions.overdue(eid):
        notify("N06", entity_id=eid, recipients=({a.owner_id} if a.owner_id else set()) | team, link="/ohs/actions",
               title=_("OHS action overdue: %(t)s") % {"t": a.title})
        out["actions"] += 1
    out["permits_expired"] += permits.expire_due(eid)
