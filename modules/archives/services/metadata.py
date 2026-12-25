"""Metadata of folders and documents: referentials (domains of values, fields, types and their profile),
validation of values against a type's profile, folders and the documents attached to them."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal, InvalidOperation
from typing import Any

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator, validate_email
from django.db import transaction
from django.utils.text import slugify
from django.utils.translation import gettext as _

from omni.core.permissions import ensure_perm

from .. import permissions as perms
from ..models import Document, DomainValue, FilingNode, Folder, MetadataField, RecordType, TypeField, ValueDomain

F = MetadataField.DataType


# ── Validation (pattern T2) ──────────────────────────────────────────────────────────────────────
def _convert(field: MetadataField, raw: Any) -> Any:
    if isinstance(raw, str):
        raw = raw.strip()
    t = field.data_type
    if t in (F.TEXT, F.LONG_TEXT):
        value = str(raw)
        if field.max_length and len(value) > field.max_length:
            raise ValueError(_("At most %(n)s characters.") % {"n": field.max_length})
        return value
    if t == F.INTEGER:
        return int(raw)
    if t == F.DECIMAL:
        try:
            return str(Decimal(str(raw).replace(",", ".")))
        except InvalidOperation as e:
            raise ValueError(_("Enter a number.")) from e
    if t == F.DATE:
        return dt.date.fromisoformat(str(raw)).isoformat()
    if t == F.BOOLEAN:
        return raw in (True, "true", "on", "1", 1, "oui", "yes")
    if t == F.LIST:
        if not field.domain_id or not DomainValue.objects.filter(domain_id=field.domain_id, code=raw,
                                                                 is_active=True).exists():
            raise ValueError(_("Choose a value of the list."))
        return str(raw)
    if t == F.EMAIL:
        validate_email(raw)
        return raw
    if t == F.URL:
        URLValidator()(raw)
        return raw
    return raw


def clean_metadata(record_type: RecordType | None, values: dict | None, *, previous: dict | None = None) -> dict:
    """Values checked against the type's profile: required, data type, list values, read-only kept, defaults."""
    values, previous = dict(values or {}), dict(previous or {})
    if record_type is None:
        return {}
    out, errors = {}, {}
    for tf in record_type.profile.select_related("field").filter(field__is_active=True):
        f = tf.field
        if tf.readonly and f.code in previous:
            out[f.code] = previous[f.code]
            continue
        raw = values.get(f.code)
        if raw in (None, "") and tf.default_value and f.code not in previous:
            raw = tf.default_value
        if raw in (None, "") and f.data_type != F.BOOLEAN:
            if tf.mandatory:
                errors[f"metadata.{f.code}"] = [_("This field is required.")]
            continue
        try:
            out[f.code] = _convert(f, raw)
        except (ValueError, ValidationError) as e:
            errors[f"metadata.{f.code}"] = [getattr(e, "messages", [str(e)])[0]]
    if errors:
        raise ValidationError(errors)
    return out


def form_fields(record_type: RecordType | None, values: dict | None = None) -> list[dict]:
    """The fields of a type's profile, ready for a form (with list values)."""
    if record_type is None:
        return []
    values = values or {}
    rows = []
    for tf in record_type.profile.select_related("field", "field__domain").filter(field__is_active=True,
                                                                                  visible=True):
        f = tf.field
        rows.append({
            "code": f.code, "name": f.name, "help": f.description, "data_type": f.data_type,
            "required": tf.mandatory, "readonly": tf.readonly, "default": tf.default_value, "group": tf.group,
            "value": values.get(f.code, tf.default_value or None),
            "options": ([{"value": v.code, "label": v.label} for v in f.domain.values.filter(is_active=True)]
                        if f.data_type == F.LIST and f.domain else []),
        })
    return rows


# ── Referentials (manage_plan) ───────────────────────────────────────────────────────────────────
def _code(text: str) -> str:
    return slugify(text or "").replace("-", "_")[:50]


def save_domain(*, actor, entity_id: int, domain: ValueDomain | None = None, name: str, code: str = "",
                description: str = "", is_active: bool = True, values: list[dict] | None = None) -> ValueDomain:
    ensure_perm(actor, perms.MANAGE_PLAN, entity_id=entity_id)
    with transaction.atomic():
        domain = domain or ValueDomain(entity_id=entity_id, code=_code(code or name).upper())
        domain.name, domain.description, domain.is_active = name.strip(), description, is_active
        domain.full_clean()
        domain.save()
        if values is not None:
            keep = []
            for i, v in enumerate(values):
                label = str(v.get("label") or "").strip()
                if not label:
                    continue
                code = _code(str(v.get("code") or label))
                obj, _created = DomainValue.objects.update_or_create(
                    domain=domain, code=code, defaults={"label": label, "order": i, "is_active": True})
                keep.append(obj.pk)
            domain.values.exclude(pk__in=keep).update(is_active=False)  # used values stay readable
    return domain


def save_field(*, actor, entity_id: int, field: MetadataField | None = None, **data: Any) -> MetadataField:
    ensure_perm(actor, perms.MANAGE_PLAN, entity_id=entity_id)
    field = field or MetadataField(entity_id=entity_id, code=_code(data.get("code") or data.get("name", "")))
    for k in ("name", "description", "data_type", "max_length", "searchable", "is_active"):
        if k in data:
            setattr(field, k, data[k])
    if "domain_id" in data:
        field.domain_id = data["domain_id"] or None
        if field.domain_id and not ValueDomain.objects.filter(pk=field.domain_id, entity_id=entity_id).exists():
            raise ValidationError({"domain_id": [_("Unknown domain of values.")]})
    if field.data_type == F.LIST and not field.domain_id:
        raise ValidationError({"domain_id": [_("A list field needs a domain of values.")]})
    if field.pk and field.data_type != MetadataField.objects.get(pk=field.pk).data_type and field.profiles.exists():
        raise ValidationError({"data_type": [_("The type of a field used by a profile cannot change.")]})
    field.full_clean()
    field.save()
    return field


@transaction.atomic
def save_type(*, actor, entity_id: int, record_type: RecordType | None = None, profile: list[dict] | None = None,
              document_type_ids: list[int] | None = None, **data: Any) -> RecordType:
    """A type and its profile: profile = [{field_id, mandatory, visible, readonly, default_value}] in order."""
    ensure_perm(actor, perms.MANAGE_PLAN, entity_id=entity_id)
    t = record_type or RecordType(entity_id=entity_id, kind=data.get("kind") or RecordType.Kind.DOCUMENT,
                                  code=_code(data.get("code") or data.get("name", "")).upper())
    for k in ("name", "description", "code_prefix", "order", "is_active"):
        if k in data:
            setattr(t, k, data[k])
    if "default_node_id" in data:
        t.default_node_id = data["default_node_id"] or None
        if t.default_node_id and not FilingNode.objects.filter(pk=t.default_node_id, entity_id=entity_id).exists():
            raise ValidationError({"default_node_id": [_("Choose a heading of this entity.")]})
    t.full_clean()
    t.save()
    if profile is not None:
        ids = [int(p["field_id"]) for p in profile]
        if MetadataField.objects.filter(pk__in=ids, entity_id=entity_id).count() != len(set(ids)):
            raise ValidationError({"profile": [_("Unknown metadata field.")]})
        t.profile.exclude(field_id__in=ids).delete()
        for i, p in enumerate(profile):
            TypeField.objects.update_or_create(record_type=t, field_id=int(p["field_id"]), defaults={
                "mandatory": bool(p.get("mandatory")), "visible": p.get("visible", True) is not False,
                "readonly": bool(p.get("readonly")), "default_value": str(p.get("default_value") or ""),
                "group": str(p.get("group") or ""), "order": i})
    from ..metadata_defaults import sync_type_value
    sync_type_value(t)
    if document_type_ids is not None and t.kind == RecordType.Kind.FOLDER:
        t.document_types.set(RecordType.objects.filter(pk__in=document_type_ids, entity_id=entity_id,
                                                       kind=RecordType.Kind.DOCUMENT))
    return t


# ── Folders ──────────────────────────────────────────────────────────────────────────────────────
def _type(entity_id: int, type_id, kind: str) -> RecordType | None:
    if not type_id:
        return None
    t = RecordType.objects.filter(pk=type_id, entity_id=entity_id, kind=kind, is_active=True).first()
    if t is None:
        raise ValidationError({"type_id": [_("Choose an active type of this entity.")]})
    return t


def _reference(entity_id: int, t: RecordType | None) -> str:
    prefix = (t.code_prefix if t else "") or "DOS"
    year = dt.date.today().year
    n = Folder.objects.filter(entity_id=entity_id, reference__startswith=f"{prefix}-{year}-").count() + 1
    return f"{prefix}-{year}-{n:04d}"


@transaction.atomic
def save_folder(*, actor, entity_id: int, folder: Folder | None = None, title: str | None = None,
                type_id: int | None = None, node_id: int | None = None, parent_id=None,
                metadata: dict | None = None, status: str | None = None, producer_id=None) -> Folder:
    ensure_perm(actor, perms.ADD if folder is None else perms.CHANGE, entity_id=entity_id)
    creating = folder is None
    if creating:
        t = _type(entity_id, type_id, RecordType.Kind.FOLDER)
        node_id = node_id or (t.default_node_id if t else None)
        folder = Folder(entity_id=entity_id, folder_type=t, owner=actor, created_by=actor,
                        reference=_reference(entity_id, t))
        if producer_id is None:
            from ..selectors import actor_unit_id
            folder.producer_id = actor_unit_id(actor, entity_id)
    if producer_id is not None:
        from .archive import _producer
        folder.producer_id = _producer(entity_id, producer_id)
    if title is not None:
        folder.title = title.strip()
    if node_id:
        if not FilingNode.objects.filter(pk=node_id, entity_id=entity_id, is_active=True).exists():
            raise ValidationError({"node_id": [_("Choose an active heading of this entity.")]})
        folder.node_id = node_id
    elif creating:
        raise ValidationError({"node_id": [_("Choose a heading of the filing plan.")]})
    if parent_id is not None:
        parent = Folder.objects.filter(pk=parent_id, entity_id=entity_id).first() if parent_id else None
        if parent_id and (parent is None or parent.pk == folder.pk):
            raise ValidationError({"parent_id": [_("Choose another folder of this entity.")]})
        folder.parent = parent
    if status in (Folder.Status.OPEN, Folder.Status.CLOSED):
        folder.status = status
    if metadata is not None or creating:
        folder.metadata = clean_metadata(folder.folder_type, metadata, previous=folder.metadata)
    folder.updated_by = actor
    folder.full_clean()
    folder.save()
    return folder


def check_attach(document_entity_id: int, folder: Folder, doc_type: RecordType | None) -> None:
    if folder.entity_id != document_entity_id:
        raise ValidationError({"folder_id": [_("Choose a folder of this entity.")]})
    if folder.status != Folder.Status.OPEN:
        raise ValidationError({"folder_id": [_("This folder is closed.")]})
    allowed = folder.folder_type.document_types.all() if folder.folder_type else RecordType.objects.none()
    if doc_type and allowed.exists() and doc_type not in allowed:
        raise ValidationError({"type_id": [_("This folder does not accept this document type.")]})


@transaction.atomic
def describe_document(*, actor, document: Document, folder_id=None, type_id=None,
                      metadata: dict | None = None, detach: bool = False) -> Document:
    """Attach a document to a folder, set its type and its metadata."""
    ensure_perm(actor, perms.CHANGE, entity_id=document.entity_id)
    doc = Document.objects.select_for_update().get(pk=document.pk)
    if type_id is not None:
        doc.doc_type = _type(doc.entity_id, type_id, RecordType.Kind.DOCUMENT)
    if detach:
        doc.folder = None
    elif folder_id:
        folder = Folder.objects.filter(pk=folder_id).first()
        if folder is None:
            raise ValidationError({"folder_id": [_("Unknown folder.")]})
        check_attach(doc.entity_id, folder, doc.doc_type)
        doc.folder = folder
        if folder.producer_id:  # a document in a folder takes the folder's producer
            doc.producer_id = folder.producer_id
    if metadata is not None or type_id is not None:
        doc.metadata = clean_metadata(doc.doc_type, metadata if metadata is not None else doc.metadata,
                                      previous=doc.metadata)
    doc.updated_by = actor
    doc.save(update_fields=["folder", "doc_type", "metadata", "producer", "updated_by", "updated_at"])
    return doc
