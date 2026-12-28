"""Studio of dashboards: indicators on any data without code, and a free grid layout of the widgets.

No module changes. A custom indicator is registered in the core indicator registry (omni/indicators.py) as any
module's indicator: module 37 shows, computes, colours, snapshots and alerts on it with its own rules. The grid
keeps x / y / width / height beside the widgets of module 37 (its order and width stay in step for the
other screens and the PDF).

RG01 — an indicator reads only the records of its entity, and is shown only to the holders of the view right of
the module that owns the data (over the whole entity, as for every indicator).
RG02 — only concrete fields may be used; fields that would reveal secrets or personal data (password, salary,
health…) are refused, as in the global search.
RG03 — sum, average, min and max need a numeric field; the count needs none.
RG04 — with a date field the indicator is a flow over the period, with a series by day (≤ 31 days) or by month;
without it, it is a level today (stock).
RG05 — the grid has 12 columns; a widget is 1 to 12 wide and 1 to 8 high.
"""
from __future__ import annotations

import datetime as dt
import json
from decimal import Decimal

from django.apps import apps
from django.db import models
from django.db.models import Avg, Count, Max, Min, Sum
from django.db.models.functions import TruncDay, TruncMonth
from django.http import JsonResponse

from omni import indicators
from omni.api import _auth
from omni.search_generic import SECRET
from omni.sector import RuleError

from .models import CustomIndicator, Placement

NUMERIC = (models.IntegerField, models.DecimalField, models.FloatField, models.PositiveIntegerField,
           models.PositiveSmallIntegerField, models.BigIntegerField, models.SmallIntegerField)
AGG = {"sum": Sum, "avg": Avg, "min": Min, "max": Max}


def _model(source: str):
    try:
        model = apps.get_model(source)
    except (LookupError, ValueError):
        return None
    if not model._meta.app_label.startswith("omni_") or not any(f.name == "entity" for f in model._meta.fields):
        return None
    return model


def module_of(model) -> str:
    from omni.sector import SECTOR
    for prefix, conf in SECTOR.items():
        if conf["app_label"] == model._meta.app_label:
            return prefix
    return model._meta.app_label.removeprefix("omni_")


def _field(model, name: str, field: str):
    try:
        f = model._meta.get_field(name)
    except Exception:  # noqa: BLE001
        raise RuleError("RG02", f"Champ « {name} » inconnu.", field=field) from None
    if not getattr(f, "concrete", False) or SECRET.search(name):
        raise RuleError("RG02", f"Le champ « {name} » ne peut pas servir à un indicateur.", field=field)
    return f


def validate(ci: CustomIndicator) -> None:
    model = _model(ci.source)
    if model is None:
        raise RuleError("RG01", "Données inconnues ou non rattachées à une entité.", field="source")
    if ci.aggregate != "count":
        if not ci.field:
            raise RuleError("RG03", "Choisissez le champ numérique à calculer.", field="field")
        if not isinstance(_field(model, ci.field, "field"), NUMERIC):
            raise RuleError("RG03", "Ce calcul demande un champ numérique.", field="field")
    if ci.date_field and not isinstance(_field(model, ci.date_field, "date_field"),
                                        (models.DateField, models.DateTimeField)):
        raise RuleError("RG04", "Le champ daté doit être une date.", field="date_field")
    if not isinstance(ci.filters or {}, dict):
        raise RuleError("RG02", "Les filtres sont une liste champ → valeur.", field="filters")
    for key in (ci.filters or {}):
        _field(model, key.split("__")[0], "filters")


def compute_for(ci_id: int):
    def compute(*, entity_id: int, start: dt.date, end: dt.date) -> indicators.Value:
        ci = CustomIndicator.objects.filter(pk=ci_id, entity_id=entity_id, is_active=True).first()
        model = _model(ci.source) if ci else None
        if model is None:  # another entity's indicator, or removed meanwhile: no value
            return indicators.Value(None)
        qs = model._base_manager.filter(entity_id=entity_id, **(ci.filters or {}))
        if hasattr(model, "archived_at"):
            qs = qs.filter(archived_at__isnull=True)
        metric = Count("pk") if ci.aggregate == "count" else AGG[ci.aggregate](ci.field)
        if not ci.date_field:
            return indicators.Value(qs.aggregate(v=metric)["v"])
        f = model._meta.get_field(ci.date_field)
        rng = {f"{ci.date_field}__date__range" if isinstance(f, models.DateTimeField)
               else f"{ci.date_field}__range": (start, end)}
        qs = qs.filter(**rng)
        trunc = (TruncDay if (end - start).days <= 31 else TruncMonth)(ci.date_field)
        series = [(r["at"].strftime("%d/%m" if (end - start).days <= 31 else "%m/%Y"), r["v"])
                  for r in qs.annotate(at=trunc).values("at").annotate(v=metric).order_by("at") if r["at"]]
        return indicators.Value(qs.aggregate(v=metric)["v"], series=series)
    return compute


def publish(ci: CustomIndicator) -> None:
    indicators.unregister(ci.code)
    model = _model(ci.source)
    if not ci.is_active or model is None:
        return
    indicators.register(indicators.Indicator(
        code=ci.code, module="dashboards_studio", label=ci.name, permission=f"{module_of(model)}.view",
        compute=compute_for(ci.pk), unit=ci.unit, direction=ci.direction, stock=not ci.date_field,
        shapes=("kpi", "trend", "bar", "line") if ci.date_field else ("kpi", "trend", "line")))


_loaded = False


def load_all(**kwargs) -> None:
    global _loaded
    if _loaded:
        return
    _loaded = True
    try:
        for ci in CustomIndicator.objects.filter(is_active=True):
            publish(ci)
    except Exception:  # noqa: BLE001 — tables not migrated yet
        _loaded = False


def register() -> None:
    from django.core.signals import request_started
    from django.db.models.signals import post_delete, post_save, pre_save
    pre_save.connect(lambda sender, instance, **kw: validate(instance), sender=CustomIndicator,
                     dispatch_uid="dashboards_studio_validate", weak=False)
    post_save.connect(lambda sender, instance, **kw: publish(instance), sender=CustomIndicator,
                      dispatch_uid="dashboards_studio_publish", weak=False)
    post_delete.connect(lambda sender, instance, **kw: indicators.unregister(instance.code), sender=CustomIndicator,
                        dispatch_uid="dashboards_studio_unpublish", weak=False)
    request_started.connect(load_all, dispatch_uid="dashboards_studio_load", weak=False)


# ---- grid layout ---------------------------------------------------------------------------------

def layout(dashboard) -> list[dict]:
    out, y = [], 0
    for w in dashboard.widgets.all().select_related("placement"):
        p = getattr(w, "placement", None)
        if p is None:
            p = Placement(widget=w, x=0, y=y, w=min(12, w.width * 3), h=2)
        y = max(y, p.y + p.h)
        out.append({"widget": str(w.pk), "indicator": w.indicator, "title": w.title, "x": p.x, "y": p.y, "w": p.w,
                    "h": p.h})
    return out


def save_layout(*, actor, dashboard, items: list[dict]) -> list[dict]:
    from django.db import transaction

    from modules.dashboards.selectors import can_edit
    from modules.dashboards.services.boards import reorder_widgets
    if not can_edit(actor, dashboard):
        raise PermissionError("dashboards.edit")
    widgets = {str(w.pk): w for w in dashboard.widgets.all()}
    clean = []
    for it in items:
        w = widgets.get(str(it.get("widget")))
        if w is None:
            continue
        x, y = int(it.get("x", 0)), int(it.get("y", 0))
        width, height = int(it.get("w", 3)), int(it.get("h", 2))
        if not (1 <= width <= 12 and 1 <= height <= 8 and 0 <= x and x + width <= 12 and y >= 0):
            raise RuleError("RG05", "Position hors de la grille (12 colonnes, hauteur 1 à 8).", field="layout")
        clean.append((w, x, y, width, height))
    with transaction.atomic():
        for w, x, y, width, height in clean:
            Placement.objects.update_or_create(widget=w, defaults={"x": x, "y": y, "w": width, "h": height})
            type(w).objects.filter(pk=w.pk).update(width=max(1, min(4, round(width / 3))))
        ordered = [str(w.pk) for w, x, y, *_ in sorted(clean, key=lambda c: (c[2], c[1]))]
        ordered += [k for k in widgets if k not in ordered]
        reorder_widgets(actor=actor, dashboard=dashboard, ids=ordered)
    return layout(dashboard)


def layout_view(request, pk):
    from modules.dashboards.models import Dashboard
    from modules.dashboards.selectors import can_see
    if denied := _auth(request):
        return denied
    d = Dashboard.objects.filter(pk=pk).first()
    if d is None or not can_see(request.user, d):
        return JsonResponse({"message": "Not found"}, status=404)
    if request.method == "POST":
        try:
            items = json.loads(request.body or "{}").get("layout", [])
            return JsonResponse({"layout": save_layout(actor=request.user, dashboard=d, items=items)})
        except PermissionError:
            return JsonResponse({"message": "Forbidden"}, status=403)
        except RuleError as e:
            return JsonResponse({"errors": e.message_dict}, status=422)
        except (ValueError, TypeError):
            return JsonResponse({"errors": {"layout": ["Grille illisible."]}}, status=422)
    return JsonResponse({"layout": layout(d), "columns": 12})


def sources_view(request):
    """GET dashboards_studio/sources?entity=… → data the user may build indicators on, with usable fields."""
    from omni.core.models import Entity
    from omni.core.permissions import has_perm
    if denied := _auth(request):
        return denied
    raw = request.GET.get("entity", "")
    entity = Entity.objects.filter(pk=int(raw)).first() if raw.isdigit() else None
    if entity is None:
        return JsonResponse({"data": []})
    out = []
    for model in apps.get_models():
        if _model(model._meta.label) is None:
            continue
        module = module_of(model)
        if module not in (entity.enabled_modules or []) or not has_perm(request.user, f"{module}.view",
                                                                         entity_id=entity.pk):
            continue
        fields = [{"name": f.name, "label": str(f.verbose_name),
                   "kind": "number" if isinstance(f, NUMERIC) else
                   "date" if isinstance(f, (models.DateField, models.DateTimeField)) else "other"}
                  for f in model._meta.concrete_fields if not SECRET.search(f.name) and f.name != "id"]
        out.append({"source": model._meta.label, "module": module, "label": str(model._meta.verbose_name_plural),
                    "fields": fields})
    return JsonResponse({"data": sorted(out, key=lambda r: (r["module"], r["label"]))})


def preview(obj: CustomIndicator, *, actor=None, **body) -> dict:
    v = indicators.compute(obj.code, entity_id=obj.entity_id, period=str(body.get("period", "30d")), user=actor)
    value = v.value
    return {"value": str(value) if isinstance(value, Decimal) else value, "series": [[k, str(x)] for k, x in v.series]}
