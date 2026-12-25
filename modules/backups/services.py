"""Module 141 — backups and imports of one app for one entity (engine: omni/backup.py).

Rights: `<app>.backup` to make and download a backup, `<app>.restore` to import one (both held by the
app's Administrator profile). A backup is read only by its author and by those who may restore the app.
"""
from __future__ import annotations

import datetime as dt
import shutil
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from omni import backup as engine
from omni.core import audit
from omni.core.activation import is_enabled
from omni.core.models import Entity
from omni.core.permissions import PermissionDenied, has_perm
from omni.core.settings import get_setting

from .models import BackupJob

MB = 1024 * 1024


def root() -> Path:
    return Path(getattr(settings, "OMNI_BACKUP_ROOT", settings.BASE_DIR / "var" / "backups"))


def folder(job: BackupJob) -> Path:
    path = root() / str(job.pk)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _ensure(actor, verb: str, module: str, entity_id: int) -> None:
    if not has_perm(actor, f"{module}.{verb}", entity_id=entity_id):
        raise PermissionDenied(f"{module}.{verb}")


def can(actor, module: str, entity_id: int) -> dict:
    return {"backup": has_perm(actor, f"{module}.backup", entity_id=entity_id),
            "restore": has_perm(actor, f"{module}.restore", entity_id=entity_id)}


def summary(module: str) -> dict:
    tables, skipped = engine.plan(module)
    return {"module": module, "version": engine.version_of(module), "tables": [t.label for t in tables],
            "skipped_tables": skipped}


# ── Backups ──────────────────────────────────────────────────────────────────────────────────────

def create_backup(*, actor, entity: Entity, module: str, automatic: bool = False) -> BackupJob:
    if not automatic:
        _ensure(actor, "backup", module, entity.pk)
    if not engine.backupable(module):
        raise ValidationError({"module": ["Cette application n'a pas de données propres à sauvegarder."]})
    job = BackupJob.objects.create(entity=entity, module=module, kind=BackupJob.Kind.BACKUP, created_by=actor,
                                   automatic=automatic)
    if automatic:
        run_backup(job.pk)
    else:
        from .tasks import backup_task
        transaction.on_commit(lambda: backup_task.delay(job.pk))
    return job


def _progress(job: BackupJob):
    def set_progress(value: int) -> None:
        BackupJob.objects.filter(pk=job.pk).update(progress=value)
    return set_progress


def run_backup(job_id: int) -> None:
    job = BackupJob.objects.select_related("entity").get(pk=job_id)
    job.status = BackupJob.Status.RUNNING
    job.save(update_fields=["status"])
    try:
        part = int(get_setting("backups", "part_size_mb", entity=job.entity)) * MB
        stamp = timezone.localtime().strftime("%Y-%m-%d-%H%M")
        job.manifest = engine.export(job.module, job.entity, folder(job), part_size=part, stamp=stamp,
                                     progress=_progress(job))
        job.status, job.progress = BackupJob.Status.READY, 100
    except Exception as e:  # noqa: BLE001 — the screen shows why
        job.status, job.error = BackupJob.Status.FAILED, str(e)[:2000]
    job.finished_at = timezone.now()
    job.save()
    audit.log(actor=job.created_by, action="backups.backup", obj=job,
              data={"module": job.module, "status": job.status, "counts": job.manifest.get("counts", {})})


def downloads(job: BackupJob) -> list[dict]:
    m = job.manifest
    out = [m["main"]] if m.get("main") else []
    return out + [p for p in m.get("parts", []) if p.get("size") is not None]


def open_download(*, actor, job: BackupJob, name: str) -> Path:
    if job.created_by_id != actor.pk and not has_perm(actor, f"{job.module}.restore", entity_id=job.entity_id):
        raise PermissionDenied(f"{job.module}.restore")
    if name not in {d["name"] for d in downloads(job)}:
        raise ValidationError({"name": ["Fichier inconnu."]})
    return folder(job) / name


# ── Imports ──────────────────────────────────────────────────────────────────────────────────────

def start_import(*, actor, entity: Entity, module: str, main, parts=()) -> BackupJob:
    """Store the uploaded archive and its parts, check them and simulate the import (nothing is saved)."""
    _ensure(actor, "restore", module, entity.pk)
    if not is_enabled(module, entity.pk):
        raise ValidationError({"module": ["Installez d'abord l'application depuis le marketplace."]})
    job = BackupJob.objects.create(entity=entity, module=module, kind=BackupJob.Kind.IMPORT, created_by=actor)
    target = folder(job) / "upload"
    target.mkdir(exist_ok=True)
    for upload in (main, *parts):
        name = Path(upload.name).name
        with open(target / name, "wb") as fh:
            for chunk in upload.chunks():
                fh.write(chunk)
    job.manifest = {"main": Path(main.name).name, "parts": [Path(p.name).name for p in parts]}
    job.save(update_fields=["manifest"])
    from .tasks import simulate_task
    transaction.on_commit(lambda: simulate_task.delay(job.pk))
    return job


def _archive(job: BackupJob) -> engine.Archive:
    up = folder(job) / "upload"
    archive = engine.read(up / job.manifest["main"], [up / p for p in job.manifest.get("parts", [])])
    if archive.manifest["module"] != job.module:
        raise engine.BackupError(f"Cette sauvegarde est celle de « {archive.manifest['module']} », "
                                 f"pas de « {job.module} ».")
    return archive


def simulate(job_id: int) -> None:
    job = BackupJob.objects.select_related("entity").get(pk=job_id)
    job.status = BackupJob.Status.RUNNING
    job.save(update_fields=["status"])
    try:
        archive = _archive(job)
        report = engine.apply(archive, job.entity, actor=job.created_by, simulate=True, progress=_progress(job))
        report["source"] = {k: archive.manifest[k] for k in ("entity", "created_at", "version", "counts")}
        report["missing_parts"] = engine.missing_parts(archive)
        job.report, job.status, job.progress = report, BackupJob.Status.READY, 100
    except Exception as e:  # noqa: BLE001
        job.status, job.error = BackupJob.Status.FAILED, str(e)[:2000]
    job.finished_at = timezone.now()
    job.save()


def confirm_import(*, actor, job: BackupJob) -> BackupJob:
    _ensure(actor, "restore", job.module, job.entity_id)
    if job.kind != BackupJob.Kind.IMPORT or job.status != BackupJob.Status.READY:
        raise ValidationError({"status": ["Lancez d'abord la simulation."]})
    if job.created_by_id != actor.pk:
        raise PermissionDenied(f"{job.module}.restore")
    job.status, job.progress = BackupJob.Status.RUNNING, 0
    job.save(update_fields=["status", "progress"])
    from .tasks import import_task
    transaction.on_commit(lambda: import_task.delay(job.pk))
    return job


def run_import(job_id: int) -> None:
    job = BackupJob.objects.select_related("entity", "created_by").get(pk=job_id)
    try:
        archive = _archive(job)
        safety = None
        if archive.manifest["entity"]["id"] == job.entity_id:       # restore: keep a way back first
            safety = create_backup(actor=job.created_by, entity=job.entity, module=job.module, automatic=True)
        report = engine.apply(archive, job.entity, actor=job.created_by, simulate=False, progress=_progress(job))
        report["source"] = job.report.get("source")
        report["safety_backup"] = safety.pk if safety else None
        job.report, job.status, job.progress = report, BackupJob.Status.DONE, 100
    except Exception as e:  # noqa: BLE001
        job.status, job.error = BackupJob.Status.FAILED, str(e)[:2000]
    job.finished_at = timezone.now()
    job.save()
    audit.log(actor=job.created_by, action="backups.import", obj=job,
              data={"module": job.module, "status": job.status, "mode": job.report.get("mode"),
                    "created": job.report.get("created"), "updated": job.report.get("updated"),
                    "deleted": job.report.get("deleted")})


# ── Lists and retention ──────────────────────────────────────────────────────────────────────────

def jobs(*, actor, entity_id: int, module: str):
    allowed = can(actor, module, entity_id)
    if not (allowed["backup"] or allowed["restore"]):
        raise PermissionDenied(f"{module}.backup")
    qs = BackupJob.objects.filter(entity_id=entity_id, module=module)
    return qs if allowed["restore"] else qs.filter(created_by=actor)


def purge(now=None) -> int:
    """Delete the files and jobs older than the retention, keeping the last backup of each app."""
    now = now or timezone.now()
    removed = 0
    keep = set()
    for entity_id, module in BackupJob.objects.filter(kind="backup", status="ready").values_list(
            "entity_id", "module").distinct():
        last = BackupJob.objects.filter(entity_id=entity_id, module=module, kind="backup", status="ready").first()
        keep.add(last.pk)
    for job in BackupJob.objects.select_related("entity").exclude(pk__in=keep):
        days = int(get_setting("backups", "retention_days", entity=job.entity))
        if job.created_at < now - dt.timedelta(days=days):
            shutil.rmtree(root() / str(job.pk), ignore_errors=True)
            job.delete()
            removed += 1
    return removed
