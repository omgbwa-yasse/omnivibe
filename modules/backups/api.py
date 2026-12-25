"""Thin API of module 141: what an app's backup holds, the jobs, backup, download, import (simulate, confirm)."""
from __future__ import annotations

from django.http import FileResponse
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.decorators import api_view, parser_classes
from rest_framework.exceptions import NotFound
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework.response import Response

from omni import backup as engine
from omni.core.models import Entity
from omni.core.permissions import accessible_entities

from . import services
from .models import BackupJob


def _entity(request, raw) -> Entity:
    try:
        entity_id = int(raw)
    except (TypeError, ValueError):
        raise serializers.ValidationError({"entity": ["Required."]}) from None
    entity = accessible_entities(request.user).filter(pk=entity_id).first()
    if entity is None:
        raise NotFound()
    return entity


def _job(job: BackupJob) -> dict:
    who = job.created_by
    return {"id": job.pk, "module": job.module, "kind": job.kind, "status": job.status, "progress": job.progress,
            "automatic": job.automatic, "created_at": job.created_at, "finished_at": job.finished_at,
            "created_by": (who.get_full_name() or who.get_username()) if who else None, "error": job.error,
            "counts": job.manifest.get("counts", {}), "version": job.manifest.get("version"),
            "files": len(job.manifest.get("files", [])) if job.kind == "backup" else None,
            "downloads": services.downloads(job) if job.kind == "backup" else [], "report": job.report}


@api_view(["GET", "POST"])
@parser_classes([JSONParser, MultiPartParser])
def app_backups(request, module: str):
    """GET ?entity= : what the backup holds, the rights and the jobs. POST {entity} : make a backup."""
    try:
        engine.app_config(module)
    except engine.BackupError:
        raise NotFound() from None
    if request.method == "POST":
        entity = _entity(request, request.data.get("entity"))
        return Response(_job(services.create_backup(actor=request.user, entity=entity, module=module)), status=201)
    entity = _entity(request, request.query_params.get("entity"))
    can = services.can(request.user, module, entity.pk)
    jobs = services.jobs(actor=request.user, entity_id=entity.pk, module=module)[:30] \
        if can["backup"] or can["restore"] else []
    return Response({**services.summary(module), "can": can, "jobs": [_job(j) for j in jobs]})


@api_view(["GET"])
def job_detail(request, pk: int):
    job = get_object_or_404(BackupJob, pk=pk, entity__in=accessible_entities(request.user))
    services.jobs(actor=request.user, entity_id=job.entity_id, module=job.module).get(pk=job.pk)
    return Response(_job(job))


@api_view(["GET"])
def download(request, pk: int, name: str):
    job = get_object_or_404(BackupJob, pk=pk, kind="backup", entity__in=accessible_entities(request.user))
    path = services.open_download(actor=request.user, job=job, name=name)
    return FileResponse(open(path, "rb"), as_attachment=True, filename=name, content_type="application/zip")


@api_view(["POST"])
@parser_classes([MultiPartParser])
def start_import(request, module: str):
    """Multipart: entity, main (the main .zip), parts (the file archives, any number)."""
    entity = _entity(request, request.data.get("entity"))
    main = request.FILES.get("main")
    if main is None:
        raise serializers.ValidationError({"main": ["Déposez l'archive principale de la sauvegarde."]})
    job = services.start_import(actor=request.user, entity=entity, module=module, main=main,
                                parts=request.FILES.getlist("parts"))
    job.refresh_from_db()
    return Response(_job(job), status=201)


@api_view(["POST"])
def confirm(request, pk: int):
    job = get_object_or_404(BackupJob, pk=pk, kind="import", entity__in=accessible_entities(request.user))
    job = services.confirm_import(actor=request.user, job=job)
    job.refresh_from_db()
    return Response(_job(job))
