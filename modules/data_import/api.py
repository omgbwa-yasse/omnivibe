"""Thin API of module 123: importers, analyse (multipart), run (simulate or import), history."""
from __future__ import annotations

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers
from rest_framework.decorators import api_view, parser_classes
from rest_framework.exceptions import NotFound
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework.response import Response

from omni import imports
from omni.core.permissions import accessible_entities, has_perm

from . import services
from .models import ImportJob

PREVIEW_ROWS = 10


def _entity(request, raw) -> int:
    try:
        entity_id = int(raw)
    except (TypeError, ValueError):
        raise serializers.ValidationError({"entity": ["Required."]}) from None
    if not accessible_entities(request.user).filter(pk=entity_id).exists():
        raise NotFound()
    return entity_id


def _job(job: ImportJob) -> dict:
    return {"id": job.id, "importer": job.importer, "file_name": job.file_name, "status": job.status,
            "headers": job.headers, "preview": job.rows[:PREVIEW_ROWS], "total": job.total, "mapping": job.mapping,
            "created": job.created, "failed": job.failed, "errors": job.errors,
            "created_at": job.created_at, "finished_at": job.finished_at,
            "created_by": job.created_by.get_full_name() or job.created_by.get_username()}


@extend_schema(parameters=[OpenApiParameter("entity", int, required=True)])
@api_view(["GET"])
def importers(request):
    entity_id = _entity(request, request.query_params.get("entity"))
    return Response([{"code": i.code, "module": i.module, "label": str(i.label), "help": str(i.help),
                      "fields": [{"name": c.name, "label": str(c.label), "required": c.required,
                                  "help": str(c.help)} for c in i.fields],
                      "example": i.example}
                     for i in imports.all_importers() if has_perm(request.user, i.permission, entity_id=entity_id)])


@api_view(["POST"])
@parser_classes([MultiPartParser])
def analyse(request):
    """A01, A02 — upload; returns headers, preview and the suggested mapping."""
    entity_id = _entity(request, request.data.get("entity"))
    upload = request.FILES.get("file")
    if upload is None:
        raise serializers.ValidationError({"file": ["Required."]})
    try:
        imports.get(str(request.data.get("importer", "")))
    except LookupError:
        raise serializers.ValidationError({"importer": ["Unknown."]}) from None
    job = services.analyse(actor=request.user, entity_id=entity_id, importer_code=request.data["importer"],
                           file_name=upload.name, raw=upload.read())
    return Response(_job(job), status=201)


@api_view(["GET"])
def detail(request, pk: int):
    """The author's own import (draft or done), with the importer's columns."""
    job = get_object_or_404(ImportJob.objects.select_related("created_by"), pk=pk, created_by=request.user)
    importer = imports.get(job.importer)
    return Response({**_job(job), "label": str(importer.label), "help": str(importer.help),
                     "fields": [{"name": c.name, "label": str(c.label), "required": c.required, "help": str(c.help)}
                                for c in importer.fields]})


class RunSerializer(serializers.Serializer):
    mapping = serializers.DictField(child=serializers.IntegerField(allow_null=True))
    dry_run = serializers.BooleanField(default=True)


@extend_schema(request=RunSerializer)
@api_view(["POST"])
@parser_classes([JSONParser])
def run(request, pk: int):
    """A03 simulate / A04 import."""
    job = get_object_or_404(ImportJob, pk=pk, created_by=request.user)
    s = RunSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    return Response(services.run(actor=request.user, job=job, mapping=s.validated_data["mapping"],
                                 dry_run=s.validated_data["dry_run"]))


@extend_schema(parameters=[OpenApiParameter("entity", int, required=True)])
@api_view(["GET"])
def jobs(request):
    """A05 — imports done in the entity (author, file, counts, errors)."""
    entity_id = _entity(request, request.query_params.get("entity"))
    codes = [i.code for i in imports.all_importers() if has_perm(request.user, i.permission, entity_id=entity_id)]
    qs = ImportJob.objects.filter(entity_id=entity_id, status=ImportJob.Status.DONE, importer__in=codes)
    return Response([_job(j) for j in qs.select_related("created_by")[:50]])
