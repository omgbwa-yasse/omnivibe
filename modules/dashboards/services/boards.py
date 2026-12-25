"""Dashboards and widgets (F02–F06). One function per activity of docs/04-activites.md."""
from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni import indicators
from omni.core import audit
from omni.core.activation import ensure_enabled
from omni.core.models import Unit
from omni.core.permissions import PermissionDenied, ensure_perm

from .. import events, selectors
from .. import permissions as perms
from .. import settings as conf
from ..models import Dashboard, DashboardPreference, Period, Shape, Widget

V = Dashboard.Visibility


def _use(actor, entity_id: int) -> None:
    ensure_enabled("dashboards", entity_id)
    if not selectors.uses(actor, entity_id):
        raise PermissionDenied(perms.USE)


def _edit(actor, d: Dashboard) -> None:
    if not selectors.can_edit(actor, d):
        raise PermissionDenied(perms.MANAGE_SHARED if d.is_shared else perms.USE)


def _name(name: str) -> str:
    name = (name or "").strip()
    if not name:
        raise ValidationError({"name": [_("Give a name.")]})
    if len(name) > 120:
        raise ValidationError({"name": [_("120 characters at most.")]})
    return name


@transaction.atomic
def create_dashboard(*, actor, entity_id: int, name: str) -> Dashboard:
    """A01."""
    _use(actor, entity_id)
    d = Dashboard.objects.create(entity_id=entity_id, name=_name(name), owner=actor, created_by=actor,
                                 updated_by=actor)
    audit.log(actor=actor, action="dashboards.dashboard_created", obj=d, data={"name": d.name})
    events.emit(events.DASHBOARD_CREATED, id=str(d.id), entity_id=entity_id, actor_id=actor.pk)
    return d


def _locked(d: Dashboard) -> Dashboard:
    d = Dashboard.objects.select_for_update().get(pk=d.pk)
    if d.archived_at:
        raise ValidationError({"__all__": [_("Restore the dashboard first.")]})
    return d


@transaction.atomic
def rename_dashboard(*, actor, dashboard: Dashboard, name: str) -> Dashboard:
    d = _locked(dashboard)
    _edit(actor, d)
    d.name, d.updated_by = _name(name), actor
    d.save(update_fields=["name", "updated_by", "updated_at"])
    return d


@transaction.atomic
def share_dashboard(*, actor, dashboard: Dashboard, visibility: str, unit_id: int | None = None,
                    entity_default: bool = False) -> Dashboard:
    """A06 — RG03; the entity default must be shared with the whole entity."""
    d = _locked(dashboard)
    _edit(actor, d)
    ensure_perm(actor, perms.SHARE, entity_id=d.entity_id)
    if visibility not in V.values:
        raise ValidationError({"visibility": [_("Unknown visibility.")]})
    unit = None
    if visibility == V.UNIT:
        unit = Unit.objects.filter(pk=unit_id, entity_id=d.entity_id, is_active=True).first() if unit_id else None
        if unit is None:
            raise ValidationError({"unit_id": [_("Choose an active unit of the entity.")]})
    if entity_default and visibility != V.ENTITY:
        raise ValidationError({"is_entity_default": [_("The default dashboard must be shared with the entity.")]})
    if entity_default:
        Dashboard.objects.filter(entity_id=d.entity_id, is_entity_default=True).exclude(pk=d.pk) \
            .update(is_entity_default=False)
    d.visibility, d.unit, d.is_entity_default, d.updated_by = visibility, unit, entity_default, actor
    d.save(update_fields=["visibility", "unit", "is_entity_default", "updated_by", "updated_at"])
    audit.log(actor=actor, action="dashboards.dashboard_shared", obj=d,
              data={"visibility": visibility, "unit_id": unit.pk if unit else None, "default": entity_default})
    if d.is_shared:
        events.emit(events.DASHBOARD_SHARED, id=str(d.id), entity_id=d.entity_id, actor_id=actor.pk,
                    visibility=visibility)
    return d


@transaction.atomic
def archive_dashboard(*, actor, dashboard: Dashboard) -> Dashboard:
    """A12 — RG08: an archived dashboard is no longer the entity default."""
    d = _locked(dashboard)
    _edit(actor, d)
    d.archived_at, d.is_entity_default, d.updated_by = timezone.now(), False, actor
    d.save(update_fields=["archived_at", "is_entity_default", "updated_by", "updated_at"])
    audit.log(actor=actor, action="dashboards.dashboard_archived", obj=d)
    return d


@transaction.atomic
def restore_dashboard(*, actor, dashboard: Dashboard) -> Dashboard:
    d = Dashboard.objects.select_for_update().get(pk=dashboard.pk)
    _edit(actor, d)
    if not d.archived_at:
        raise ValidationError({"__all__": [_("The dashboard is not archived.")]})
    d.archived_at, d.updated_by = None, actor
    d.save(update_fields=["archived_at", "updated_by", "updated_at"])
    audit.log(actor=actor, action="dashboards.dashboard_restored", obj=d)
    return d


@transaction.atomic
def delete_dashboard(*, actor, dashboard: Dashboard) -> None:
    """Only a private dashboard, by its owner; a shared one is archived (docs/05-etats.md)."""
    d = Dashboard.objects.select_for_update().get(pk=dashboard.pk)
    if d.owner_id != actor.pk or d.is_shared:
        raise PermissionDenied(perms.MANAGE_SHARED)
    audit.log(actor=actor, action="dashboards.dashboard_deleted", obj=d, data={"name": d.name})
    d.delete()


@transaction.atomic
def copy_dashboard(*, actor, dashboard: Dashboard, name: str = "") -> Dashboard:
    """A11 — private copy of a visible dashboard."""
    if not selectors.can_see(actor, dashboard) or dashboard.archived_at:
        raise PermissionDenied(perms.USE)
    new = create_dashboard(actor=actor, entity_id=dashboard.entity_id,
                           name=name or _("Copy of %(name)s") % {"name": dashboard.name})
    Widget.objects.bulk_create([
        Widget(entity_id=w.entity_id, dashboard=new, indicator=w.indicator, title=w.title, shape=w.shape,
               period=w.period, width=w.width, order=w.order, target=w.target, warn_at=w.warn_at,
               alert_at=w.alert_at, created_by=actor, updated_by=actor)
        for w in dashboard.widgets.all()])
    return new


def set_default(*, actor, dashboard: Dashboard) -> None:
    """F06 — personal default."""
    if not selectors.can_see(actor, dashboard) or dashboard.archived_at:
        raise PermissionDenied(perms.USE)
    DashboardPreference.objects.update_or_create(user=actor, entity_id=dashboard.entity_id,
                                                 defaults={"dashboard": dashboard})


WIDGET_FIELDS = ("title", "shape", "period", "width", "target", "warn_at", "alert_at")


def _check_widget(actor, entity_id: int, data: dict) -> None:
    """RG02 — known indicator the editor may see, shape it supports, valid period and width."""
    try:
        ind = indicators.get(data["indicator"])
    except indicators.UnknownIndicator:
        raise ValidationError({"indicator": [_("Unknown indicator.")]}) from None
    if not indicators.can_see(actor, ind, entity_id):
        raise PermissionDenied(ind.permission)
    if data.get("shape", Shape.KPI) not in ind.shapes:
        raise ValidationError({"shape": [_("This indicator cannot be shown this way.")]})
    if data.get("period", Period.D30) not in Period.values:
        raise ValidationError({"period": [_("Unknown period.")]})
    if not 1 <= int(data.get("width", 1)) <= 4:
        raise ValidationError({"width": [_("Between 1 and 4.")]})


@transaction.atomic
def add_widget(*, actor, dashboard: Dashboard, indicator: str, **fields) -> Widget:
    """A02/A03 — RG02, RG03, RG05."""
    d = _locked(dashboard)
    _edit(actor, d)
    data = {"indicator": indicator, **{k: v for k, v in fields.items() if k in WIDGET_FIELDS}}
    _check_widget(actor, d.entity_id, data)
    if d.widgets.count() >= conf.max_widgets(d.entity_id):
        raise ValidationError({"__all__": [_("This dashboard already has the maximum number of widgets.")]})
    last = d.widgets.order_by("-order").values_list("order", flat=True).first()
    return Widget.objects.create(entity_id=d.entity_id, dashboard=d, order=(last or 0) + 1, created_by=actor,
                                 updated_by=actor, **data)


@transaction.atomic
def update_widget(*, actor, widget: Widget, changes: dict) -> Widget:
    w = Widget.objects.select_for_update().select_related("dashboard").get(pk=widget.pk)
    d = _locked(w.dashboard)
    _edit(actor, d)
    data = {"indicator": w.indicator, **{f: getattr(w, f) for f in WIDGET_FIELDS},
            **{k: v for k, v in changes.items() if k in WIDGET_FIELDS}}
    _check_widget(actor, d.entity_id, data)
    for k in WIDGET_FIELDS:
        setattr(w, k, data[k])
    w.updated_by = actor
    w.save()
    return w


@transaction.atomic
def remove_widget(*, actor, widget: Widget) -> None:
    d = _locked(widget.dashboard)
    _edit(actor, d)
    widget.delete()


@transaction.atomic
def reorder_widgets(*, actor, dashboard: Dashboard, ids: list[str]) -> None:
    d = _locked(dashboard)
    _edit(actor, d)
    mine = {str(i) for i in d.widgets.values_list("id", flat=True)}
    if set(map(str, ids)) != mine:
        raise ValidationError({"ids": [_("Give every widget of the dashboard once.")]})
    for n, wid in enumerate(ids, start=1):
        Widget.objects.filter(pk=wid).update(order=n)
