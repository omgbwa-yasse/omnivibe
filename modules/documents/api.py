"""Thin API of module 121: letterhead, templates, preview (A05–A08)."""
from __future__ import annotations

from django.http import HttpResponse
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from omni.core.permissions import accessible_entities, ensure_perm, has_perm

from . import registry, services
from .models import Letterhead

ENTITY = [OpenApiParameter("entity", int, required=True)]


def _entity_id(request) -> int:
    raw = request.query_params.get("entity") or request.data.get("entity")
    try:
        entity_id = int(raw)
    except (TypeError, ValueError):
        raise serializers.ValidationError({"entity": ["Required."]}) from None
    if not accessible_entities(request.user).filter(pk=entity_id).exists():
        raise NotFound()
    return entity_id


class LetterheadSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200, allow_blank=True, default="")
    lines = serializers.CharField(allow_blank=True, default="")
    footer = serializers.CharField(allow_blank=True, default="")


class TemplateSerializer(serializers.Serializer):
    subject = serializers.CharField(max_length=200, allow_blank=True, default="")
    body = serializers.CharField()


@extend_schema(parameters=ENTITY, request=LetterheadSerializer)
@api_view(["GET", "PUT"])
def letterhead(request):
    """A05 — the entity header and mandatory mentions."""
    entity_id = _entity_id(request)
    if request.method == "PUT":
        s = LetterheadSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        services.save_letterhead(actor=request.user, entity_id=entity_id, **s.validated_data)
    head = Letterhead.objects.filter(entity_id=entity_id).first()
    return Response({"title": head.title if head else "", "lines": head.lines if head else "",
                     "footer": head.footer if head else "",
                     "can_edit": has_perm(request.user, services.ADMIN, entity_id=entity_id)})


@extend_schema(parameters=ENTITY)
@api_view(["GET"])
def templates(request):
    """A08 — delivered templates, with the entity's own version when it has one."""
    entity_id = _entity_id(request)
    rows = []
    for spec in registry.all_specs():
        subject, body, custom = services.current(entity_id, spec.code)
        rows.append({"code": spec.code, "module": spec.module, "name": spec.name, "subject": subject, "body": body,
                     "customised": custom, "fields": spec.fields, "default_subject": spec.subject,
                     "default_body": spec.body})
    return Response({"templates": rows, "can_edit": has_perm(request.user, services.ADMIN, entity_id=entity_id)})


@extend_schema(parameters=ENTITY, request=TemplateSerializer)
@api_view(["PUT", "DELETE"])
def template_detail(request, code: str):
    """A06 save the entity version, A07 back to the delivered text."""
    entity_id = _entity_id(request)
    try:
        registry.spec(code)
    except LookupError:
        raise NotFound() from None
    if request.method == "DELETE":
        services.reset_template(actor=request.user, entity_id=entity_id, code=code)
        return Response(status=204)
    s = TemplateSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    services.save_template(actor=request.user, entity_id=entity_id, code=code, **s.validated_data)
    return Response({"code": code, "customised": True})


@extend_schema(parameters=ENTITY, request=TemplateSerializer)
@api_view(["POST"])
def preview(request, code: str):
    """Preview a template (saved or being edited) as PDF, filled with its sample values."""
    entity_id = _entity_id(request)
    ensure_perm(request.user, services.ADMIN, entity_id=entity_id)
    try:
        spec = registry.spec(code)
    except LookupError:
        raise NotFound() from None
    body = request.data.get("body") or None
    if body:
        services.validate_body(body)
    subject = request.data.get("subject")
    title = services.fill(subject, spec.sample) if subject else ""
    pdf = (services.render_pdf(entity_id=entity_id, body=body, context=spec.sample, title=title) if body
           else services.render_pdf(entity_id=entity_id, code=code, context=spec.sample))
    response = HttpResponse(pdf, content_type="application/pdf")
    response["Content-Disposition"] = f'inline; filename="{code}.pdf"'
    response["X-Content-Type-Options"] = "nosniff"
    return response
