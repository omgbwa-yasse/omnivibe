"""F14 — documents of the file and completeness (RG25, RG26), pattern T12."""
from __future__ import annotations

import datetime as dt
from pathlib import PurePath

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit

from .. import permissions as perms
from ..models import ContractType, DocumentRequirement, DocumentType, Employee, EmployeeDocument
from ..selectors import can_on, contract_in_force
from ..settings import allowed_extensions, as_int
from .common import actor_or_none, require_on

MAGIC = {"pdf": [b"%PDF"], "png": [b"\x89PNG"], "jpg": [b"\xff\xd8\xff"], "jpeg": [b"\xff\xd8\xff"]}


def _check_file(entity_id: int, upload: UploadedFile) -> str:
    """RG25 — extension in P14, size ≤ P29, real type consistent with the extension."""
    ext = PurePath(upload.name or "").suffix.lower().lstrip(".")
    if ext not in allowed_extensions(entity_id):
        raise ValidationError({"file": [_("This type of file is not accepted.")]})
    if upload.size and upload.size > as_int("documents.max_size_mb", entity_id) * 1024 * 1024:
        raise ValidationError({"file": [_("The file is too large.")]})
    head = upload.read(8)
    upload.seek(0)
    if ext in MAGIC and not any(head.startswith(m) for m in MAGIC[ext]):
        raise ValidationError({"file": [_("The content of the file does not match its extension.")]})
    return ext


@transaction.atomic
def add_document(*, actor, employee: Employee, document_type: DocumentType, upload: UploadedFile,
                 reference: str = "", issued_on: dt.date | None = None,
                 expires_on: dt.date | None = None) -> EmployeeDocument:
    """F14 — a newer document of the same type replaces the previous one (kept, status `replaced`)."""
    require_on(actor, perms.MANAGE_DOCUMENTS, employee)
    if employee.anonymized_at:
        raise ValidationError({"__all__": [_("This file is anonymised.")]})
    if document_type.entity_id != employee.entity_id:
        raise ValidationError({"document_type": [_("Choose a type of this entity.")]})
    if document_type.confidential and not can_on(actor, perms.VIEW_SENSITIVE, employee):
        raise ValidationError({"document_type": [_("This type of document is confidential.")]})
    if document_type.has_expiry and not expires_on:
        raise ValidationError({"expires_on": [_("Give the expiry date.")]})
    if issued_on and expires_on and expires_on < issued_on:
        raise ValidationError({"expires_on": [_("The expiry is before the issue date.")]})
    _check_file(employee.entity_id, upload)
    doc = EmployeeDocument(entity_id=employee.entity_id, employee=employee, document_type=document_type, file=upload,
                           original_name=(upload.name or "")[:200], size=upload.size or 0,
                           content_type=getattr(upload, "content_type", "") or "", reference=reference,
                           issued_on=issued_on, expires_on=expires_on, created_by=actor_or_none(actor))
    doc.save()
    previous = employee.documents.filter(document_type=document_type, status=EmployeeDocument.Status.VALID) \
        .exclude(pk=doc.pk)
    previous.update(status=EmployeeDocument.Status.REPLACED, replaced_by=doc)
    audit.log(actor=actor, action="hr.document_added", obj=employee,
              data={"type": document_type.code, "document": str(doc.pk)})
    return doc


@transaction.atomic
def delete_document(*, actor, document: EmployeeDocument) -> EmployeeDocument:
    """S05 — to the bin; the file is purged later (never immediately)."""
    require_on(actor, perms.MANAGE_DOCUMENTS, document.employee)
    document.status, document.deleted_at = EmployeeDocument.Status.DELETED, timezone.now()
    document.save(update_fields=["status", "deleted_at", "updated_at"])
    audit.log(actor=actor, action="hr.document_deleted", obj=document.employee, data={"document": str(document.pk)})
    return document


def can_read_document(user, document: EmployeeDocument) -> bool:
    employee = document.employee
    if employee.user_id and employee.user_id == getattr(user, "pk", None):
        return True
    if not can_on(user, perms.VIEW, employee):
        return False
    return not document.document_type.confidential or can_on(user, perms.VIEW_SENSITIVE, employee)


def requirements_for(employee: Employee, contract_type: ContractType | None = None,
                     on: dt.date | None = None) -> list[DocumentRequirement]:
    on = on or timezone.localdate()
    if contract_type is None and (c := contract_in_force(employee, on)):
        contract_type = c.contract_type
    foreign = employee.nationality.upper() != (employee.entity.country or "").upper()
    minor = employee.age_on(on) < as_int("age.majority", employee.entity_id)
    qs = DocumentRequirement.objects.filter(entity_id=employee.entity_id, document_type__is_active=True).filter(
        Q(employee_type__isnull=True) | Q(employee_type_id=employee.employee_type_id)).filter(
        Q(contract_type__isnull=True) | Q(contract_type=contract_type))
    if not foreign:
        qs = qs.filter(foreigners_only=False)
    if not minor:
        qs = qs.filter(minors_only=False)
    return list(qs.select_related("document_type"))


def missing_required(employee: Employee, contract_type: ContractType | None = None,
                     on: dt.date | None = None) -> list[dict]:
    """RG26 — required documents without a valid, unexpired copy."""
    on = on or timezone.localdate()
    valid = set(employee.documents.filter(status=EmployeeDocument.Status.VALID).filter(
        Q(expires_on__isnull=True) | Q(expires_on__gte=on)).values_list("document_type_id", flat=True))
    out, seen = [], set()
    for r in requirements_for(employee, contract_type, on):
        if r.document_type_id in valid or r.document_type_id in seen:
            continue
        seen.add(r.document_type_id)
        out.append({"document_type_id": str(r.document_type_id), "name": r.document_type.name,
                    "blocking": r.blocking})
    return out


def completeness(employee: Employee, on: dt.date | None = None) -> int:
    """RG26 — % of required documents present and valid."""
    required = {r.document_type_id for r in requirements_for(employee, on=on)}
    if not required:
        return 100
    missing = {m["document_type_id"] for m in missing_required(employee, on=on)}
    return round(100 * (len(required) - len(missing)) / len(required))
