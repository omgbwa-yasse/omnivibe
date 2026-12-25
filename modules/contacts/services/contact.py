"""Business logic of contacts: one function per activity (docs/04-activites.md) and transition
(docs/05-etats.md). Views never change a contact without going through here.
"""
from __future__ import annotations

from typing import Any

from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.errors import InvalidTransition
from omni.core.permissions import ensure_perm

from .. import events
from .. import permissions as perms
from ..models import Contact
from ..selectors import find_duplicates

EDITABLE_FIELDS = ("name", "company_id", "job_title", "email", "phone", "address", "city", "country", "tags",
                   "notes")


def _locked(contact: Contact) -> Contact:
    return Contact.objects.select_for_update().get(pk=contact.pk)


def _validate(contact: Contact) -> None:
    errors: dict[str, list[str]] = {}
    contact.refresh_search_keys()
    if contact.country:
        contact.country = contact.country.upper()
    try:
        contact.full_clean()
    except ValidationError as e:
        errors.update(e.message_dict)
    if not isinstance(contact.tags, list) or not all(isinstance(t, str) for t in contact.tags):
        errors["tags"] = [_("Tags must be a list of words.")]
    if contact.company_id and "company" not in errors:
        if contact.kind != Contact.Kind.PERSON:
            errors["company"] = [_("Only a person can belong to an organization.")]
        elif not Contact.objects.filter(pk=contact.company_id, entity_id=contact.entity_id,
                                        kind=Contact.Kind.COMPANY, archived_at__isnull=True).exists():
            errors["company"] = [_("Choose an active organization of this entity.")]
    if errors:
        raise ValidationError(errors)


def _save(contact: Contact, actor, fields: list[str]) -> None:
    contact.updated_by = actor
    contact.save(update_fields=[*fields, "updated_by", "updated_at"])


# ── A01 ───────────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def create_contact(*, actor, entity_id: int, kind: str, name: str, allow_duplicate: bool = False,
                   **fields: Any) -> Contact:
    """A01 — Create a contact. A01/A02: refused while a possible duplicate is not confirmed."""
    ensure_perm(actor, perms.ADD, entity_id=entity_id)
    unknown = set(fields) - set(EDITABLE_FIELDS)
    if unknown:
        raise ValidationError({f: [_("Unknown field.")] for f in sorted(unknown)})
    contact = Contact(entity_id=entity_id, kind=kind, name=(name or "").strip(), created_by=actor,
                      updated_by=actor, **fields)
    _validate(contact)
    if not allow_duplicate:
        duplicates = find_duplicates(entity_id=entity_id, name=contact.name, email=contact.email,
                                     phone=contact.phone)
        if duplicates:
            raise ValidationError({"duplicate_of": [str(d.id) for d in duplicates]})
    contact.save()
    audit.log(actor=actor, action=events.CREATED, obj=contact, data={"name": contact.name})
    events.emit(events.CREATED, **events.payload(contact, actor))
    return contact


# ── A03 ───────────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def update_contact(*, contact: Contact, actor, changes: dict[str, Any]) -> Contact:
    """A03 — Edit a contact. The type never changes (modules extending it depend on it)."""
    contact = _locked(contact)
    if not contact.is_active:
        raise InvalidTransition(contact.state, "update")
    ensure_perm(actor, perms.CHANGE, entity_id=contact.entity_id)
    forbidden = sorted(set(changes) - set(EDITABLE_FIELDS))
    if forbidden:
        raise ValidationError({f: [_("This field cannot be changed.")] for f in forbidden})
    if changes.get("company_id") == contact.pk:
        raise ValidationError({"company": [_("Choose an active organization of this entity.")]})
    before = {f: getattr(contact, f) for f in changes}
    for f, v in changes.items():
        setattr(contact, f, v)
    _validate(contact)
    changed = [f for f in changes if before[f] != getattr(contact, f)]
    if not changed:
        return contact
    db_fields = [f.removesuffix("_id") for f in changed] + ["normalized_name", "phone_digits"]
    _save(contact, actor, db_fields)
    # Personal values are not copied into the journal: only the names of the changed fields.
    audit.log(actor=actor, action=events.UPDATED, obj=contact, data={"fields": changed})
    events.emit(events.UPDATED, **events.payload(contact, actor), fields=changed)
    return contact


# ── A04 / A05 ─────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def archive_contact(*, contact: Contact, actor) -> Contact:
    """A04 — Archive (never delete): it stays in every history but leaves selection lists."""
    contact = _locked(contact)
    if not contact.is_active:
        raise InvalidTransition(contact.state, "archive")
    ensure_perm(actor, perms.ARCHIVE, entity_id=contact.entity_id)
    if contact.kind == Contact.Kind.COMPANY and contact.members.filter(archived_at__isnull=True).exists():
        raise ValidationError({"__all__": [_("Archive or detach the people of this organization first.")]})
    contact.archived_at = timezone.now()
    _save(contact, actor, ["archived_at"])
    audit.log(actor=actor, action=events.ARCHIVED, obj=contact)
    events.emit(events.ARCHIVED, **events.payload(contact, actor))
    return contact


@transaction.atomic
def restore_contact(*, contact: Contact, actor) -> Contact:
    """A05 — Restore an archived contact (not one absorbed by a merge)."""
    contact = _locked(contact)
    if contact.state != Contact.State.ARCHIVED:
        raise InvalidTransition(contact.state, "restore")
    ensure_perm(actor, perms.ARCHIVE, entity_id=contact.entity_id)
    contact.archived_at = None
    _save(contact, actor, ["archived_at"])
    audit.log(actor=actor, action=events.RESTORED, obj=contact)
    events.emit(events.RESTORED, **events.payload(contact, actor))
    return contact


# ── A06 ───────────────────────────────────────────────────────────────────────────────────
def _references(model: type[models.Model]):
    """Every foreign key pointing to Contact, in any installed module (no import of their code).

    Includes Contact's own `company` (people of an absorbed organization) and `merged_into`
    (records previously absorbed by the absorbed one now point to the kept one).
    """
    for rel in model._meta.related_objects:
        # Seen from Contact, a foreign key elsewhere is a one-to-many reverse relation.
        if rel.one_to_many or rel.one_to_one:
            yield rel.related_model, rel.field.name


@transaction.atomic
def merge_contacts(*, keep: Contact, absorbed: Contact, actor) -> Contact:
    """A06 — Merge `absorbed` into `keep`: every reference moves to `keep`, `absorbed` is archived.

    Works for modules installed later too: references are found through Django's relations.
    """
    keep, absorbed = _locked(keep), _locked(absorbed)
    if keep.pk == absorbed.pk:
        raise ValidationError({"absorbed": [_("Choose two different contacts.")]})
    if not keep.is_active:
        raise InvalidTransition(keep.state, "merge")
    if not absorbed.is_active:
        raise InvalidTransition(absorbed.state, "merge")
    if keep.entity_id != absorbed.entity_id:
        raise ValidationError({"absorbed": [_("Both contacts must belong to the same entity.")]})
    if keep.kind != absorbed.kind:
        raise ValidationError({"absorbed": [_("A person and an organization cannot be merged.")]})
    ensure_perm(actor, perms.MERGE, entity_id=keep.entity_id)

    moved: dict[str, int] = {}
    for model, field in _references(Contact):
        n = model._default_manager.filter(**{field: absorbed}).update(**{field: keep})
        if n:
            moved[f"{model._meta.label_lower}.{field}"] = n
    # Fill blanks of the kept record with the absorbed one's values (nothing is overwritten).
    filled = []
    for f in ("job_title", "email", "phone", "address", "city", "country", "notes"):
        if not getattr(keep, f) and getattr(absorbed, f):
            setattr(keep, f, getattr(absorbed, f))
            filled.append(f)
    keep.tags = sorted(set(keep.tags) | set(absorbed.tags))
    keep.refresh_search_keys()
    _save(keep, actor, [*filled, "tags", "normalized_name", "phone_digits"])

    absorbed.archived_at, absorbed.merged_into = timezone.now(), keep
    _save(absorbed, actor, ["archived_at", "merged_into"])
    audit.log(actor=actor, action=events.MERGED, obj=keep, data={"absorbed": absorbed.name, "moved": moved})
    audit.log(actor=actor, action=events.MERGED, obj=absorbed, data={"into": keep.name})
    events.emit(events.MERGED, **events.payload(keep, actor), absorbed_id=str(absorbed.id), moved=moved)
    return keep
