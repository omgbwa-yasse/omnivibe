"""Map view of the Studio objects that carry a position.

No module changes: points are read through the Studio services (visible_records, serialize_record), so the map
shows only the records the user may see, without the personal fields they may not read.

RG01 — latitude and longitude are numeric fields of the object; a record without a valid position (−90..90,
−180..180) is not drawn, and counted apart.
RG02 — the colour comes from a choice field: one colour per value, in the order of its choices.
RG03 — the bubble shows the chosen fields only, never a personal field the reader may not see.
RG04 — at most P01 points are sent at once.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation

from django.http import JsonResponse

from modules.studio import services as studio
from modules.studio.models import FieldDefinition
from omni.api import _auth
from omni.core.settings import get_setting
from omni.sector import RuleError

from .models import MapView

NUMBER = {FieldDefinition.Type.DECIMAL, FieldDefinition.Type.INTEGER, FieldDefinition.Type.FORMULA,
          FieldDefinition.Type.TEXT}
PALETTE = ["#2563eb", "#16a34a", "#dc2626", "#d97706", "#7c3aed", "#0891b2", "#db2777", "#4b5563"]


def validate(v: MapView) -> None:
    fields = {f.code: f for f in v.object.fields.filter(is_archived=False)}
    for name in ("lat_field", "lng_field"):
        f = fields.get(getattr(v, name))
        if f is None or f.type not in NUMBER:
            raise RuleError("RG01", "Choisissez un champ numérique de l'objet.", field=name)
    if v.color_field and (v.color_field not in fields or fields[v.color_field].type != FieldDefinition.Type.CHOICE):
        raise RuleError("RG02", "La couleur suit un champ choix de l'objet.", field="color_field")
    if v.object.module.entity_id != v.entity_id:
        raise RuleError("RG01", "Cet objet n'appartient pas à l'entité.", field="object")


def _num(value, low: int, high: int):
    try:
        n = Decimal(str(value).replace(",", "."))
    except (InvalidOperation, ValueError):
        return None
    return float(n) if low <= n <= high else None


def points(view: MapView, user) -> dict:
    obj = view.object
    fields = {f.code: f for f in obj.fields.filter(is_archived=False)}
    colors = {}
    if view.color_field:
        for i, c in enumerate(fields[view.color_field].choices or []):
            code = c.get("code") if isinstance(c, dict) else str(c).lower()
            label = c.get("label") if isinstance(c, dict) else str(c)
            colors[code] = {"label": label, "color": PALETTE[i % len(PALETTE)]}
    qs = studio.visible_records(user, obj)
    if view.filters:
        qs = qs.filter(**{f"data__{k}": v for k, v in view.filters.items() if k in fields})
    limit = int(get_setting("studio_maps", "max_points", entity=view.entity_id) or 2000)
    out, missing, cache = [], 0, {}
    for r in qs.order_by("-updated_at")[:limit]:
        shown = studio.serialize_record(user, r, cache)
        lat, lng = _num(shown["data"].get(view.lat_field), -90, 90), _num(shown["data"].get(view.lng_field), -180, 180)
        if lat is None or lng is None:
            missing += 1
            continue
        key = str(shown["data"].get(view.color_field, "")) if view.color_field else ""
        out.append({"id": r.pk, "title": str(shown["title"]), "lat": lat, "lng": lng,
                    "color": colors.get(key, {}).get("color", PALETTE[0]),
                    "info": [{"label": fields[c].label, "value": shown["data"].get(c)} for c in view.label_fields
                             if c in fields and c in shown["data"]],
                    "link": f"/studio/apps/{obj.module.code}/{obj.code}"})
    return {"name": view.name, "points": out, "missing": missing,
            "legend": [{"label": v["label"], "color": v["color"]} for v in colors.values()]}


def points_view(request, pk: int):
    from omni.core.permissions import has_perm
    if denied := _auth(request):
        return denied
    view = MapView.objects.filter(pk=pk, is_active=True).select_related("object__module").first()
    if view is None or not has_perm(request.user, "studio_maps.view", entity_id=view.entity_id):
        return JsonResponse({"message": "Not found"}, status=404)
    return JsonResponse(points(view, request.user))


def register() -> None:
    from django.db.models.signals import pre_save
    pre_save.connect(lambda sender, instance, **kw: validate(instance), sender=MapView,
                     dispatch_uid="studio_maps_validate", weak=False)
