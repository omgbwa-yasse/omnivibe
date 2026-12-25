"""S26 — daily task: reminder of the declarations due in P09 days (N05)."""
from __future__ import annotations

import datetime as dt

from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.activation import exclude_disabled
from omni.core.models import Entity

from .. import permissions as perms
from ..models import Declaration
from ..settings import as_int
from .common import holders, notify


def run_daily(on: dt.date | None = None) -> int:
    on = on or timezone.localdate()
    sent = 0
    for entity in exclude_disabled(Entity.objects.all(), "payroll", field="pk"):
        days = as_int("declarations.reminder_days", entity.pk)
        if not days:
            continue
        for d in Declaration.objects.filter(entity=entity, filed_at__isnull=True, due_on=on + dt.timedelta(days=days)):
            notify("N05", entity_id=entity.pk, title=_("%(t)s %(p)s due on %(d)s") % {
                "t": d.declaration_type.code, "p": d.period, "d": d.due_on},
                recipients=holders(entity.pk, perms.CLOSE), link="/payroll/reports")
            sent += 1
    return sent
