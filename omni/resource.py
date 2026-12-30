"""Generic REST resource for module models (list, detail, create, update, delete).

A module describes its API once:

    contacts = Resource(
        model=Contact, endpoint="contacts",
        fields=["id", "name", ...], writable=["name", ...],
        filters={"name", "kind"}, ordering="name",
        events={"create": "contact.created"},
    )
    urlpatterns = contacts.urls()

Responses follow the format outlet-orm expects (`{data, total, limit, offset}` for lists,
the object itself for details, `{message, errors}` with 422 for validation errors).
Objects inheriting EntityScopedModel are filtered by `?entity=<id>` or the
`X-Omni-Entity` header, and a create must name its entity.
"""
from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from django.core.exceptions import FieldError, ObjectDoesNotExist, ValidationError
from django.db import models, transaction
from django.db.models.fields.files import FieldFile
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.core.permissions import accessible_entities
from omni.events import bus

from .api import MAX_LIMIT, _auth

RESERVED = {"limit", "offset", "ordering", "fields", "include", "entity", "q", "starts"}

# Usual label fields, in order: the first one present carries the A-Z filter (`starts`).
LABEL_FIELDS = ("name", "title", "full_name", "last_name", "number", "code", "label", "subject", "reference")


def _text_fields(model: type[models.Model]) -> list[str]:
    return [f.name for f in model._meta.concrete_fields
            if f.get_internal_type() in ("CharField", "SlugField", "EmailField") and not f.choices]


def search(qs: models.QuerySet, q: str = "", starts: str = "") -> models.QuerySet:
    """`q`: any text field contains it; `starts`: the label field starts with it (picker search and A-Z)."""
    texts = _text_fields(qs.model)
    if q and texts:
        cond = models.Q()
        for name in texts:
            cond |= models.Q(**{f"{name}__icontains": q})
        if q.isdigit():
            cond |= models.Q(pk=int(q))
        qs = qs.filter(cond)
    if starts:
        label = next((n for n in LABEL_FIELDS if n in texts), texts[0] if texts else None)
        if label:
            qs = qs.filter(**{f"{label}__istartswith": starts})
    return qs


def _json_value(v: Any) -> Any:
    if isinstance(v, models.Model):
        return v.pk
    if hasattr(v, "isoformat"):
        return v.isoformat()
    if isinstance(v, FieldFile):
        return v.name or ""
    return v


@dataclass
class Resource:
    model: type[models.Model]
    endpoint: str
    fields: list[str]
    writable: list[str]
    filters: set[str]
    ordering: str = "-id"
    events: dict[str, str] = field(default_factory=dict)
    extra: dict[str, Callable[[Any], Any]] = field(default_factory=dict)  # computed fields
    select_related: tuple[str, ...] = ()
    deletable: bool = True
    before_save: Callable[[Any, bool], None] | None = None  # (obj, created), after validation
    clean_exclude: tuple[str, ...] = ()  # fields set by before_save (e.g. a register number)

    # ── serialization ────────────────────────────────────────────────
    def serialize(self, obj) -> dict:
        data = {}
        for f in self.fields:
            data[f] = _json_value(getattr(obj, f, None))
        for name, fn in self.extra.items():
            data[name] = fn(obj)
        return data

    @property
    def scoped(self) -> bool:
        return any(f.name == "entity" for f in self.model._meta.fields)

    def queryset(self, request):
        qs = self.model.objects.all()
        if self.select_related:
            qs = qs.select_related(*self.select_related)
        if self.scoped:
            qs = qs.filter(entity_id__in=accessible_entities(request.user).values("id"))
            eid = request.GET.get("entity") or request.headers.get("X-Omni-Entity")
            if eid:
                qs = qs.filter(entity_id=eid)
        return qs

    # ── views ────────────────────────────────────────────────────────
    def list_view(self, request):
        if denied := _auth(request):
            return denied
        if request.method == "POST":
            return self._write(request, self.model(), created=True)
        if request.method != "GET":
            return JsonResponse({"message": "Method not allowed"}, status=405)

        filters = {}
        for key, value in request.GET.items():
            if key in RESERVED:
                continue
            if key.split("__")[0] not in self.filters:
                return JsonResponse({"message": f"Unknown filter: {key}"}, status=400)
            if key.endswith("__in"):
                value = value.split(",")
            elif key.endswith("__isnull"):
                value = value == "true"
            filters[key] = value
        try:
            qs = search(self.queryset(request).filter(**filters),
                        request.GET.get("q", "").strip(), request.GET.get("starts", "").strip()[:1])
            qs = qs.order_by(*(request.GET.get("ordering") or self.ordering).split(","))
            limit = min(int(request.GET.get("limit", 50)), MAX_LIMIT)
            offset = max(int(request.GET.get("offset", 0)), 0)
            total = qs.count()
            data = [self.serialize(o) for o in qs[offset:offset + limit]]
        except (FieldError, ValidationError, ValueError) as e:
            return JsonResponse({"message": str(e)}, status=400)
        return JsonResponse({"data": data, "total": total, "limit": limit, "offset": offset})

    def detail_view(self, request, pk: int):
        if denied := _auth(request):
            return denied
        try:
            obj = self.queryset(request).get(pk=pk)
        except ObjectDoesNotExist:
            return JsonResponse({"message": "Not found"}, status=404)
        if request.method == "GET":
            return JsonResponse(self.serialize(obj))
        if request.method in ("PATCH", "PUT"):
            return self._write(request, obj, created=False)
        if request.method == "DELETE":
            if not self.deletable:
                return JsonResponse({"message": "This record cannot be deleted"}, status=409)
            obj.delete()
            return JsonResponse({}, status=204)
        return JsonResponse({"message": "Method not allowed"}, status=405)

    def _write(self, request, obj, created: bool):
        try:
            body = json.loads(request.body or "{}")
        except ValueError:
            return JsonResponse({"message": "Invalid JSON"}, status=400)
        if not isinstance(body, dict):
            return JsonResponse({"message": "Expected a JSON object"}, status=400)
        writable = list(self.writable) + (["entity_id"] if created and self.scoped else [])
        for key in writable:
            if key in body:
                value = body[key]
                if value == "" and key.endswith("_id"):
                    value = None
                setattr(obj, key, value)
        if created and self.scoped and not getattr(obj, "entity_id", None):
            eid = request.headers.get("X-Omni-Entity")
            if not eid:
                return JsonResponse({"message": "Invalid data",
                                     "errors": {"entity_id": ["An entity is required."]}}, status=422)
            obj.entity_id = eid
        if self.scoped and obj.entity_id and not accessible_entities(request.user).filter(
                pk=obj.entity_id).exists():
            return JsonResponse({"message": "Invalid data",
                                 "errors": {"entity_id": ["You have no access to this entity."]}}, status=422)
        try:
            with transaction.atomic():
                obj.full_clean(exclude=list(self.clean_exclude))
                if self.before_save:
                    self.before_save(obj, created)
                obj.save()
        except ValidationError as e:
            errors = e.message_dict if hasattr(e, "error_dict") else {"__all__": e.messages}
            return JsonResponse({"message": "Invalid data", "errors": errors}, status=422)
        obj = self.queryset(request).get(pk=obj.pk)
        data = self.serialize(obj)
        event = self.events.get("create" if created else "update")
        if event:
            bus.publish(event, data)
        return JsonResponse(data, status=201 if created else 200)

    def urls(self):
        return [
            path(f"{self.endpoint}", csrf_exempt(self.list_view)),
            path(f"{self.endpoint}/<int:pk>", csrf_exempt(self.detail_view)),
        ]
