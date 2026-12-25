"""F10 — delivered dashboards, idempotent (patron T11). Widgets are added only when the dashboard is created:
a rerun never puts back a widget the client removed."""
from __future__ import annotations

from django.db import transaction
from django.utils.translation import gettext as _

from omni import indicators

from . import settings as conf
from .models import Dashboard, Widget


@transaction.atomic
def install(entity, owner) -> dict[str, int]:
    entity_id = getattr(entity, "pk", entity)
    d, created = Dashboard.objects.get_or_create(
        entity_id=entity_id, code="direction",
        defaults={"name": _("Management"), "owner": owner, "visibility": Dashboard.Visibility.ENTITY,
                  "created_by": owner, "updated_by": owner})
    widgets = 0
    if created:
        if not Dashboard.objects.filter(entity_id=entity_id, is_entity_default=True).exists():
            d.is_entity_default = True
            d.save(update_fields=["is_entity_default"])
        kpis = [i for i in indicators.all_indicators() if "kpi" in i.shapes][:conf.max_widgets(entity_id)]
        Widget.objects.bulk_create([
            Widget(entity_id=entity_id, dashboard=d, indicator=i.code,
                   shape="trend" if "trend" in i.shapes else "kpi", order=n, created_by=owner, updated_by=owner)
            for n, i in enumerate(kpis, start=1)])
        widgets = len(kpis)
    return {"dashboards": int(created), "widgets": widgets}
