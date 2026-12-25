"""Module 123 services: analyse a file (A01, A02), simulate or import it (A03, A04)."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni import imports
from omni.core import audit
from omni.core.permissions import PermissionDenied, ensure_perm

from .models import ImportJob
from .parsing import read_table

MAX_ERRORS = 200


def suggest_mapping(importer: imports.Importer, headers: list[str]) -> dict[str, int]:
    """A02 — field → column, by name, label or alias (case, accents and spaces ignored)."""
    wanted = {}
    for col in importer.fields:
        names = {imports.normalize(col.name), imports.normalize(str(col.label)), *map(imports.normalize, col.aliases)}
        wanted[col.name] = names
    out: dict[str, int] = {}
    used: set[int] = set()
    for i, header in enumerate(headers):
        key = imports.normalize(header)
        for name, names in wanted.items():
            if name not in out and i not in used and key in names:
                out[name] = i
                used.add(i)
    return out


@transaction.atomic
def analyse(*, actor, entity_id: int, importer_code: str, file_name: str, raw: bytes) -> ImportJob:
    """A01 — read the file and keep it as a draft with a suggested mapping."""
    importer = imports.get(importer_code)
    ensure_perm(actor, importer.permission, entity_id=entity_id)
    headers, rows = read_table(file_name, raw)
    ImportJob.objects.filter(status=ImportJob.Status.DRAFT,
                             created_at__lt=timezone.now() - dt.timedelta(days=1)).delete()
    return ImportJob.objects.create(entity_id=entity_id, importer=importer.code, file_name=file_name[:255],
                                    headers=headers, rows=rows, total=len(rows), created_by=actor,
                                    mapping=suggest_mapping(importer, headers))


def _messages(exc: ValidationError) -> list[str]:
    if hasattr(exc, "message_dict"):
        return [f"{field}: {m}" if field != "__all__" else m for field, msgs in exc.message_dict.items() for m in msgs]
    return list(exc.messages)


def run(*, actor, job: ImportJob, mapping: dict[str, int], dry_run: bool) -> dict:
    """A03 simulate (everything rolled back) / A04 import. Each line is created or refused on its own."""
    if job.created_by_id != actor.pk:
        raise PermissionDenied("data_import.run")
    if job.status != ImportJob.Status.DRAFT:
        raise ValidationError({"job": [_("This import has already been done.")]})
    importer = imports.get(job.importer)
    ensure_perm(actor, importer.permission, entity_id=job.entity_id)
    width = len(job.headers)
    clean = {k: int(v) for k, v in mapping.items() if v not in (None, "") and 0 <= int(v) < width}
    missing = [str(c.label) for c in importer.fields if c.required and c.name not in clean]
    if missing:
        raise ValidationError({"mapping": [_("Choose a column for: %(fields)s") % {"fields": ", ".join(missing)}]})

    created = 0
    errors: list[dict] = []
    labels: list[str] = []
    context: dict = {}
    with transaction.atomic():
        for n, cells in enumerate(job.rows, start=2):          # line 1 is the header
            row = {name: cells[i].strip() for name, i in clean.items()}
            try:
                with transaction.atomic():
                    labels.append(importer.create(actor=actor, entity_id=job.entity_id, row=row, context=context))
                created += 1
            except ValidationError as exc:
                if len(errors) < MAX_ERRORS:
                    errors.append({"row": n, "messages": _messages(exc)})
        result = {"total": len(job.rows), "created": created, "failed": len(job.rows) - created, "errors": errors,
                  "sample": labels[:10], "dry_run": dry_run}
        if dry_run:
            transaction.set_rollback(True)
            return result
        failed = len(job.rows) - created
        job.status, job.mapping, job.created, job.failed = ImportJob.Status.DONE, clean, created, failed
        job.errors, job.rows, job.finished_at = errors, [], timezone.now()
        job.save()
        audit.log(actor=actor, action="data_import.done", obj=job,
                  data={"importer": job.importer, "file": job.file_name, "created": created, "failed": job.failed})
    return result
