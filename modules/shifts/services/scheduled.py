"""S26 — daily task: remind planners of rosters still in draft P02 days before they start."""
from __future__ import annotations

import datetime as dt

from django.utils import timezone

from omni.core.activation import exclude_disabled
from omni.core.models import Entity

from .. import permissions as perms
from ..models import Roster
from ..settings import as_int
from .common import notify


def run_daily(on: dt.date | None = None) -> dict:
    on = on or timezone.localdate()
    reminded = 0
    for entity in exclude_disabled(Entity.objects.all(), "shifts", field="pk"):
        days = as_int("roster.publish_notice_days", entity.pk)
        if not days:
            continue
        due = on + dt.timedelta(days=days)
        for r in Roster.objects.filter(entity=entity, status=Roster.Status.DRAFT, starts_on=due):
            from omni.core.models import Grant
            users = set(Grant.objects.filter(permission=perms.PUBLISH, deny=False, position__unit__entity=entity)
                        .values_list("position__assignments__user_id", flat=True))
            notify("N01", entity_id=entity.pk, recipients={u for u in users if u},
                   title=f"Planning {r} non publié (début le {r.starts_on})", link=f"/shifts?roster={r.pk}")
            reminded += 1
    return {"reminded": reminded}
