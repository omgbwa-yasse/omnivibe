"""Project of a public contract. RG01: one project per contract; it takes its name, dates, manager and cost."""
from __future__ import annotations

import datetime as dt

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.projects.services.project import create_project as new_project
from modules.public_tenders.models import Contract
from omni.core.activation import is_enabled
from omni.vertical import require

from .models import ProjectLink

ADDON = "public_tenders_projects"


@transaction.atomic
def create_project(c: Contract, actor, data=None) -> dict:
    c = Contract.objects.select_for_update().get(pk=c.pk)
    require(is_enabled(ADDON, c.entity_id), "RG01", _("This application is not enabled."))
    link = ProjectLink.objects.filter(contract=c).first()
    if link is None:
        start = c.start_on or c.notified_on or timezone.localdate()
        end = c.end_on or start + dt.timedelta(days=c.duration_days or 90)
        # The budget of the project is what the work costs us, not the price paid by the buyer.
        budget = c.bid.total_cost if c.bid and c.bid.total_cost else c.current_amount
        project = new_project(actor=actor, entity_id=c.entity_id, name=c.title[:150], start_date=start, end_date=end,
                              description=_("Public contract %(n)s, %(b)s") % {"n": c.reference or c.number,
                                                                               "b": c.buyer},
                              manager_id=c.manager_id, budget_amount=budget)
        link = ProjectLink.objects.create(entity_id=c.entity_id, contract=c, project=project, created_by=actor)
    return {"open": f"/projects/{link.project_id}"}
