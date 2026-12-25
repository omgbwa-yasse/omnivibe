"""Statistics app: filtered counts and sums of the records of any business module, with CSV / Excel export.

Works on the resources of the vertical kit (omni.vertical.REGISTRY) and of the sector modules (omni.sector.SECTOR).
Rights: the same as reading the list of the resource, for the requested entity.

GET /api/v1/statistics/<module>/<slug>?entity=1
    &<field>=<value>            exact filter (choice, relation id, boolean)
    &<field>__gte= / __lte=     range on a date or a number
    &q=<text>                   search in the text fields
    &group=<field>              group by a field (a date field is grouped by month)
    &measure=count|sum:<f>|avg:<f>
    &options=<link field>       the linked records used, for a filter list (at most 500)
    &rows=1[&limit=n]           the filtered records themselves instead of the groups (at most 5000)
    &format=json|csv|xlsx
"""
from __future__ import annotations

import csv
import io
from decimal import Decimal

from django.apps import apps
from django.db import models
from django.db.models.functions import TruncMonth
from django.http import HttpResponse, JsonResponse

from omni.core.permissions import accessible_entities, filter_queryset, has_perm

MAX_ROWS = 5000
MAX_OPTIONS = 500
NUMERIC = (models.DecimalField, models.IntegerField, models.FloatField)
TEXT = (models.CharField, models.TextField)


def _base_resources(module: str) -> list[tuple]:
    """Models of a base module (its own screens, e.g. HR, Mail): those its manifest lets read with
    `<module>.view_<model>`. Returns (model, slug, permission, hidden fields)."""
    from omni import sector, vertical

    if module in vertical.REGISTRY or module in sector.SECTOR:
        return []
    cfg = next((c for c in apps.get_app_configs()
                if getattr(getattr(c, "manifest", None), "name", None) == module), None)
    if cfg is None:
        return []
    objects = (cfg.manifest.permissions or {}).get("objects", {}) or {}
    # A module-wide reading right (maintenance.view, accounting.view_accounting…) covers the models that have
    # no view_<model> of their own.
    names = {m._meta.model_name for m in cfg.get_models()}
    actions = [a for spec in objects.values() for a in (spec.get("actions") or {})]
    wide = next((a for a in actions if a == "view" or a == f"view_{module}"), None) or next(
        (a for a in actions if a.startswith("view_") and a[5:] not in names and a != "view_sensitive"), None)
    out = []
    for model in cfg.get_models():
        spec = objects.get(model.__name__) or {}
        name = model._meta.model_name
        if not any(f.name == "entity" for f in model._meta.concrete_fields):
            continue
        if f"view_{name}" in (spec.get("actions") or {}):
            perm = f"{module}.view_{name}"
        elif wide:
            perm = f"{module}.{wide}"
        else:
            continue
        out.append((model, name, perm, set(spec.get("sensitive_fields") or ())))
    return out


def _resolve(module: str, slug: str):
    """(model, permissions that allow reading, hidden fields) of a resource, or None."""
    from omni import sector, vertical

    for r in vertical.REGISTRY.get(module, []):
        if r.endpoint.split("/", 1)[1] == slug:
            return r.model, [r.perm("view")], set()
    info = sector.SECTOR.get(module)
    if info:
        for model in apps.get_app_config(info["app_label"]).get_models():
            if sector._slug(model) == slug:
                return model, [f"{module}.view", f"{module}.manage"], set()
    for model, name, perm, hidden in _base_resources(module):
        if name == slug:
            return model, [perm], hidden
    return None


HIDDEN_TYPES = (models.BinaryField, models.FileField, models.JSONField)


def _usable(f, hidden: set) -> bool:
    return f.name not in hidden and f.attname not in hidden and not isinstance(f, HIDDEN_TYPES) \
        and f.name not in ("entity", "created_by") and not f.name.endswith(("password", "secret", "token"))


def describe(module: str, user) -> dict | None:
    """Kinds of records of a module that `user` may read, with their fields (format of the /apps screens)."""
    from omni import sector, vertical
    from omni.vertical_i18n import label_fr

    eids = list(accessible_entities(user).values_list("id", flat=True))
    can = lambda perms: any(has_perm(user, p, entity_id=e) for p in perms for e in eids)  # noqa: E731
    if module in vertical.REGISTRY:
        data = vertical.screens_describe(module)
        regs = {r.endpoint: r for r in vertical.REGISTRY[module]}
        data["resources"] = [r for r in data["resources"] if can([regs[r["endpoint"]].perm("view")])]
        return data
    if module in sector.SECTOR:
        return sector.describe(module) if can([f"{module}.view", f"{module}.manage"]) else {"resources": []}
    base = _base_resources(module)
    if not base:
        return None
    resources = []
    for model, name, perm, hidden in base:
        if not can([perm]):
            continue
        fields = []
        for f in model._meta.concrete_fields:
            if not _usable(f, hidden):
                continue
            kind = "relation" if f.many_to_one else {
                "DateField": "date", "DateTimeField": "datetime", "BooleanField": "boolean",
                "DecimalField": "decimal", "FloatField": "decimal", "IntegerField": "integer",
                "PositiveIntegerField": "integer", "PositiveSmallIntegerField": "integer",
            }.get(f.get_internal_type(), "text")
            item = {"name": f.attname, "field": f.name, "label": label_fr(str(f.verbose_name)), "type": kind}
            if f.choices:
                item["type"] = "choice"
                item["choices"] = [{"value": v, "label": label_fr(str(lbl))} for v, lbl in f.choices]
            fields.append(item)
        plural = label_fr(str(model._meta.verbose_name_plural))
        resources.append({"slug": name, "endpoint": f"{module}/{name}", "model": model.__name__,
                          "label": label_fr(str(model._meta.verbose_name)),
                          "label_plural": plural[:1].upper() + plural[1:],
                          "fields": fields})
    return {"module": module, "resources": resources}


def _field(model, name: str, hidden: set = frozenset()):
    try:
        f = model._meta.get_field(name.removesuffix("_id") if name.endswith("_id") else name)
    except Exception:
        return None
    return f if getattr(f, "concrete", False) and _usable(f, hidden) else None


def _label(value, f) -> str:
    if value is None or value == "":
        return "—"
    if f is not None and f.choices:
        from omni.vertical_i18n import label_fr
        return label_fr(str(dict(f.choices).get(value, value)))
    if f is not None and f.many_to_one:
        obj = f.related_model.objects.filter(pk=value).first()
        return str(obj) if obj else f"#{value}"
    if isinstance(value, bool):
        return "Oui" if value else "Non"
    if hasattr(value, "strftime"):
        return value.strftime("%Y-%m")
    return str(value)


def _cell(v):
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, models.Model):
        return str(v)
    if hasattr(v, "isoformat"):
        return v.isoformat()
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    return str(v)


def compute(model, entity_id: int, params, *, user=None, perms=(), hidden: set = frozenset()) -> dict:
    qs = model.objects.filter(entity_id=entity_id)
    if user is not None:                       # scope of the grants (entity or unit), like the lists
        scoped = qs.none()
        for p in perms:
            scoped = scoped | filter_queryset(qs, user, p)
        qs = scoped
    if hasattr(model, "archived_at"):
        qs = qs.filter(archived_at__isnull=True)
    for key, value in params.items():
        if key in ("entity", "group", "measure", "rows", "format", "q", "limit", "options") or value in ("", None):
            continue
        base, _, op = key.partition("__")
        f = _field(model, base, hidden)
        if f is None or f.many_to_many or op not in ("", "gte", "lte"):
            continue
        if isinstance(f, models.BooleanField):
            value = value in ("1", "true", "True")
        qs = qs.filter(**{f"{f.attname if f.many_to_one else f.name}{'__' + op if op else ''}": value})
    if q := params.get("q"):
        cond = models.Q()
        for f in model._meta.concrete_fields:
            if isinstance(f, TEXT) and not f.choices and _usable(f, hidden):
                cond |= models.Q(**{f"{f.name}__icontains": q})
        qs = qs.filter(cond)

    if name := params.get("options"):          # choices of a link filter: the linked records actually used
        f = _field(model, name, hidden)
        if f is None or not f.many_to_one:
            return {"options": []}
        ids = list(qs.exclude(**{f"{f.attname}__isnull": True}).values_list(f.attname, flat=True)
                   .distinct()[:MAX_OPTIONS])
        opts = [{"value": str(o.pk), "label": str(o)} for o in f.related_model._base_manager.filter(pk__in=ids)]
        return {"options": sorted(opts, key=lambda o: o["label"].lower())}

    measure = params.get("measure") or "count"
    kind, _, mfield = measure.partition(":")
    mf = _field(model, mfield, hidden) if mfield else None
    if kind not in ("count", "sum", "avg") or (kind != "count" and not isinstance(mf, NUMERIC)):
        kind, mf = "count", None
    agg = models.Count("pk") if kind == "count" else (models.Sum if kind == "sum" else models.Avg)(mf.name)

    from omni.vertical_i18n import label_fr

    total = qs.count()
    if params.get("rows"):
        fields = [f for f in model._meta.concrete_fields if _usable(f, hidden)]
        try:
            cap = min(int(params.get("limit") or MAX_ROWS), MAX_ROWS)
        except ValueError:
            cap = MAX_ROWS
        data = [[_cell(getattr(o, f.name)) if not (f.choices or f.many_to_one) else _label(getattr(o, f.attname), f)
                 for f in fields] for o in qs.order_by("-pk")[:cap]]
        return {"total": total, "columns": [label_fr(str(f.verbose_name)) for f in fields], "rows": data,
                "truncated": total > cap}

    overall = qs.aggregate(v=agg)["v"] or 0
    groups = []
    gname = params.get("group") or ""
    gf = _field(model, gname, hidden) if gname else None
    if gf is not None and not gf.many_to_many:
        key = gf.attname if gf.many_to_one else gf.name
        if isinstance(gf, (models.DateField, models.DateTimeField)):
            rows = qs.annotate(_g=TruncMonth(gf.name)).values("_g").annotate(v=agg, n=models.Count("pk")).order_by("_g")
            groups = [{"key": str(r["_g"])[:7] if r["_g"] else "", "label": _label(r["_g"], None),
                       "value": r["v"] or 0, "count": r["n"]} for r in rows]
        else:
            rows = qs.values(key).annotate(v=agg, n=models.Count("pk")).order_by("-v")[:500]
            groups = [{"key": r[key], "label": _label(r[key], gf), "value": r["v"] or 0, "count": r["n"]} for r in rows]
    return {"total": total, "measure": kind, "measure_field": mf.name if mf else "", "value": overall,
            "group": gname if gf is not None else "", "groups": groups}


def _export(result: dict, fmt: str, name: str) -> HttpResponse:
    if "rows" in result:
        header, rows = result["columns"], result["rows"]
    else:
        header = ["Groupe", "Fiches", "Valeur"]
        rows = [[g["label"], g["count"], _cell(g["value"])] for g in result["groups"]] or \
            [["Total", result["total"], _cell(result["value"])]]
    if fmt == "xlsx":
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        ws.title = name[:31]
        ws.append(header)
        for r in rows:
            ws.append([_cell(c) for c in r])
        buf = io.BytesIO()
        wb.save(buf)
        resp = HttpResponse(buf.getvalue(),
                            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    else:
        buf = io.StringIO()
        w = csv.writer(buf, delimiter=";")
        w.writerow(header)
        w.writerows(rows)
        resp = HttpResponse("\ufeff" + buf.getvalue(), content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="statistiques-{name}.{fmt}"'
    return resp


def statistics_view(request, module: str, slug: str):
    from omni.api import _auth

    if denied := _auth(request):
        return denied
    found = _resolve(module, slug)
    if found is None:
        return JsonResponse({"message": "Unknown resource."}, status=404)
    model, perms, hidden = found
    try:
        entity_id = int(request.GET.get("entity", ""))
    except ValueError:
        return JsonResponse({"message": "entity is required."}, status=400)
    if not (accessible_entities(request.user).filter(pk=entity_id).exists()
            and any(has_perm(request.user, p, entity_id=entity_id) for p in perms)):
        return JsonResponse({"message": "You do not have the right to do this.", "permission": perms[0]}, status=403)
    result = compute(model, entity_id, request.GET, user=request.user, perms=perms, hidden=hidden)
    fmt = request.GET.get("format", "json")
    if fmt in ("csv", "xlsx"):
        return _export(result, fmt, f"{module}-{slug}")
    return JsonResponse(result, json_dumps_params={"default": _cell})


def schema_view(request, module: str):
    from omni.api import _auth

    if denied := _auth(request):
        return denied
    data = describe(module, request.user)
    if data is None:
        return JsonResponse({"message": "Unknown module."}, status=404)
    return JsonResponse(data, json_dumps_params={"default": _cell})
