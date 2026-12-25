"""Business logic of the archives: one function per activity (docs/04-activites.md) and per
transition (docs/05-etats.md). Views and add-ons never change archives without going through here.
"""
from __future__ import annotations

import datetime as dt
import logging
from typing import Any

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.errors import InvalidTransition
from omni.core.permissions import ensure_perm

from .. import events, storage
from .. import permissions as perms
from ..files import check_upload
from ..models import Document, DocumentVersion, FilingNode, RetentionRule, StorageConfig, version_key
from .. import selectors
from ..selectors import checklist, disposal_allowed

S = Document.Status
logger = logging.getLogger("omni.archives")
NODE_FIELDS = ("code", "title", "parent_id", "retention_rule_id", "is_active")
RULE_FIELDS = ("code", "title", "retention_years", "final_action", "legal_reference", "legal_text", "notes",
               "is_active")
DOCUMENT_FIELDS = ("title", "node_id", "document_date", "confidential", "producer_id")


def _producer(entity_id: int, unit_id) -> int | None:
    """A unit of the entity, or None; anything else is refused."""
    if unit_id in (None, "", 0, "0"):
        return None
    from omni.core.models import Unit
    if not Unit.objects.filter(pk=unit_id, entity_id=entity_id).exists():
        raise ValidationError({"producer_id": [_("Choose a unit of this entity.")]})
    return int(unit_id)


def _actor(actor):
    return actor if getattr(actor, "is_authenticated", False) else None


# ── A01 retention schedule (apart from the filing plan) ─────────────────────────────────
@transaction.atomic
def save_rule(*, actor, entity_id: int, rule: RetentionRule | None = None, **fields: Any) -> RetentionRule:
    """Create (rule=None) or edit a rule of the retention schedule, with its legal reference."""
    ensure_perm(actor, perms.MANAGE_PLAN, entity_id=entity_id)
    unknown = set(fields) - set(RULE_FIELDS)
    if unknown:
        raise ValidationError({f: [_("Unknown field.")] for f in sorted(unknown)})
    rule = rule or RetentionRule(entity_id=entity_id)
    if rule.pk and rule.entity_id != entity_id:
        raise ValidationError({"__all__": [_("This rule belongs to another entity.")]})
    for f, v in fields.items():
        setattr(rule, f, v.strip() if isinstance(v, str) else v)
    rule.full_clean()
    created = rule.pk is None
    rule.save()
    audit.log(actor=actor, action="archives.rule_created" if created else "archives.rule_updated", obj=rule,
              data={k: v for k, v in fields.items() if k in ("code", "retention_years", "final_action",
                                                               "legal_reference")})
    return rule


# ── A01 filing plan ───────────────────────────────────────────────────────────────────────
@transaction.atomic
def save_node(*, actor, entity_id: int, node: FilingNode | None = None, **fields: Any) -> FilingNode:
    """A01 — Create (node=None) or edit a heading of the filing plan."""
    ensure_perm(actor, perms.MANAGE_PLAN, entity_id=entity_id)
    unknown = set(fields) - set(NODE_FIELDS)
    if unknown:
        raise ValidationError({f: [_("Unknown field.")] for f in sorted(unknown)})
    node = node or FilingNode(entity_id=entity_id)
    if node.pk and node.entity_id != entity_id:
        raise ValidationError({"__all__": [_("This heading belongs to another entity.")]})
    for f, v in fields.items():
        setattr(node, f, v)
    errors: dict[str, list[str]] = {}
    try:
        node.full_clean()
    except ValidationError as e:
        errors.update(e.message_dict)
    if node.parent_id:
        if node.parent_id == node.pk:
            errors["parent"] = [_("A heading cannot be its own parent.")]
        elif not FilingNode.objects.filter(pk=node.parent_id, entity_id=entity_id).exists():
            errors["parent"] = [_("Choose a heading of this entity.")]
    if node.retention_rule_id and not RetentionRule.objects.filter(pk=node.retention_rule_id,
                                                                    entity_id=entity_id).exists():
        errors["retention_rule"] = [_("Choose a rule of this entity's retention schedule.")]
    if errors:
        raise ValidationError(errors)
    node.save()
    audit.log(actor=actor, action=events.PLAN_CHANGED, obj=node, data={"code": node.code})
    events.emit(events.PLAN_CHANGED, node_id=node.pk, entity_id=entity_id, actor_id=getattr(actor, "id", None))
    return node


# ── A03 / A04 / A05 / A06 ─────────────────────────────────────────────────────────────────
def _add_version(document: Document, upload: UploadedFile | None, actor) -> DocumentVersion:
    """Store the file with the entity's provider, then record the version.

    If recording the version fails, the stored object is deleted at once. Django has no hook for
    a rollback happening later in the same transaction: such a rare case can leave an orphan
    object at the provider (harmless, unreferenced; see docs/07-tracabilite.md).
    """
    checked = check_upload(upload, entity_id=document.entity_id)
    number = (document.versions.order_by("-number").values_list("number", flat=True).first() or 0) + 1
    where, provider = storage.for_entity_ref(document.entity_id)
    try:
        ref = provider.save(version_key(document, number), checked.upload, checked.size, checked.mime_type)
    except storage.StorageError as e:
        raise ValidationError({"file": [_("The file could not be stored: %(error)s") % {"error": e}]}) from e

    def cleanup() -> None:
        try:
            provider.delete(ref)
        except storage.StorageError:
            pass
    version = DocumentVersion(document=document, number=number, provider=where, storage_ref=ref,
                              filename=checked.filename, mime_type=checked.mime_type, size=checked.size,
                              sha256=checked.sha256, uploaded_by=_actor(actor))
    try:
        version.save()
    except Exception:
        cleanup()
        raise
    return version


@transaction.atomic
def file_document(*, actor, entity_id: int, node_id: int, title: str, upload: UploadedFile | None,
                  document_date: dt.date | None = None, confidential: bool = False,
                  source: tuple[str, str, str] | None = None, producer_id: int | None = None) -> Document:
    """A03 — File a document in a heading. Refused while the archives are not configured."""
    ensure_perm(actor, perms.ADD, entity_id=entity_id)
    if not checklist(entity_id).complete:
        raise ValidationError({"__all__": [_("The archives are not configured yet (filing plan, retention "
                                             "rules, storage).")]})
    if not FilingNode.objects.filter(pk=node_id, entity_id=entity_id, is_active=True).exists():
        raise ValidationError({"node": [_("Choose an active heading of this entity.")]})
    document = Document(entity_id=entity_id, node_id=node_id, title=(title or "").strip(),
                        document_date=document_date, confidential=confidential,
                        created_by=_actor(actor), updated_by=_actor(actor))
    document.producer_id = _producer(entity_id, producer_id) or selectors.actor_unit_id(_actor(actor), entity_id)
    if source:
        document.source_type, document.source_id, document.source_label = source
    document.full_clean()
    check_upload(upload, entity_id=entity_id)  # validate before anything is written
    document.save()
    version = _add_version(document, upload, actor)
    audit.log(actor=actor, action=events.FILED, obj=document, data={"sha256": version.sha256, "size": version.size})
    events.emit(events.FILED, **events.payload(document, actor))
    return document


def _locked(document: Document) -> Document:
    return Document.objects.select_for_update().select_related("node").get(pk=document.pk)


def _require_active(document: Document, action: str) -> None:
    if document.status != S.ACTIVE:
        raise InvalidTransition(document.status, action)


@transaction.atomic
def add_version(*, document: Document, actor, upload: UploadedFile | None) -> DocumentVersion:
    """A04 — Add a new version (the previous ones are kept)."""
    document = _locked(document)
    _require_active(document, "add_version")
    ensure_perm(actor, perms.CHANGE, entity_id=document.entity_id)
    version = _add_version(document, upload, actor)
    document.updated_by = _actor(actor)
    document.save(update_fields=["updated_by", "updated_at"])
    audit.log(actor=actor, action=events.VERSIONED, obj=document,
              data={"version": version.number, "sha256": version.sha256})
    events.emit(events.VERSIONED, **events.payload(document, actor), version=version.number)
    return version


@transaction.atomic
def update_document(*, document: Document, actor, changes: dict[str, Any]) -> Document:
    """A05 — Edit the record (title, date, heading, confidentiality)."""
    document = _locked(document)
    _require_active(document, "update")
    ensure_perm(actor, perms.CHANGE, entity_id=document.entity_id)
    forbidden = sorted(set(changes) - set(DOCUMENT_FIELDS))
    if forbidden:
        raise ValidationError({f: [_("This field cannot be changed.")] for f in forbidden})
    if "node_id" in changes and not FilingNode.objects.filter(
            pk=changes["node_id"], entity_id=document.entity_id, is_active=True).exists():
        raise ValidationError({"node": [_("Choose an active heading of this entity.")]})
    if "producer_id" in changes:
        changes["producer_id"] = _producer(document.entity_id, changes["producer_id"])
    before = {f: getattr(document, f) for f in changes}
    for f, v in changes.items():
        setattr(document, f, v)
    document.full_clean()
    changed = [f for f in changes if before[f] != getattr(document, f)]
    if changed:
        document.updated_by = _actor(actor)
        document.save(update_fields=[f.removesuffix("_id") for f in changed] + ["updated_by", "updated_at"])
        audit.log(actor=actor, action=events.UPDATED, obj=document, data={"fields": changed})
        events.emit(events.UPDATED, **events.payload(document, actor))
    return document


@transaction.atomic
def close_document(*, document: Document, actor) -> Document:
    """A06 — Close: the retention period of the heading starts now."""
    document = _locked(document)
    _require_active(document, "close")
    ensure_perm(actor, perms.CHANGE, entity_id=document.entity_id)
    rule = document.node.effective_rule
    if rule is None:
        raise ValidationError({"node": [_("No rule of the retention schedule applies to this heading.")]})
    now = timezone.now()
    today = timezone.localdate(now)
    years = rule.retention_years
    try:
        due = today.replace(year=today.year + years)
    except ValueError:  # 29 February
        due = today.replace(year=today.year + years, day=28)
    document.status, document.closed_at, document.disposal_due_on = S.CLOSED, now, due
    document.retention_rule = rule
    document.updated_by = _actor(actor)
    document.save(update_fields=["status", "closed_at", "disposal_due_on", "retention_rule", "updated_by",
                                 "updated_at"])
    audit.log(actor=actor, action=events.CLOSED, obj=document,
              data={"due": due.isoformat(), "rule": rule.code, "legal_reference": rule.legal_reference})
    events.emit(events.CLOSED, **events.payload(document, actor))
    return document


# ── A09 / A10 final action ────────────────────────────────────────────────────────────────
@transaction.atomic
def destroy_document(*, document: Document, actor, reason: str) -> Document:
    """A09 — Destroy: every file is erased; the record, the checksums and the journal remain."""
    document = _locked(document)
    if not disposal_allowed(document, FilingNode.FinalAction.DESTROY):
        raise InvalidTransition(document.status, "destroy")
    ensure_perm(actor, perms.DISPOSE, entity_id=document.entity_id)
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError({"disposal_reason": [_("Give the reason or the reference of the destruction.")]})
    files: list[tuple[storage.StorageProvider, str]] = []
    for version in document.versions.select_related("document"):
        if version.storage_ref:
            files.append((storage.for_version(version), version.storage_ref))
            version.storage_ref = ""
            version.save(update_fields=["storage_ref"])
    document.status, document.disposed_at, document.disposal_reason = S.DESTROYED, timezone.now(), reason
    document.updated_by = _actor(actor)
    document.save(update_fields=["status", "disposed_at", "disposal_reason", "updated_by", "updated_at"])
    audit.log(actor=actor, action=events.DESTROYED, obj=document,
              data={"reason": reason, "versions": len(files)})

    def erase() -> None:  # files go only once the database agrees
        for provider, ref in files:
            try:
                provider.delete(ref)
            except storage.StorageError:
                logger.exception("destroyed document %s: file %s could not be erased", document.pk, ref)
    transaction.on_commit(erase)
    events.emit(events.DESTROYED, **events.payload(document, actor))
    return document


@transaction.atomic
def keep_document(*, document: Document, actor) -> Document:
    """A10 — Keep permanently (historical archives)."""
    document = _locked(document)
    if not disposal_allowed(document, FilingNode.FinalAction.KEEP):
        raise InvalidTransition(document.status, "keep")
    ensure_perm(actor, perms.DISPOSE, entity_id=document.entity_id)
    document.status, document.disposed_at = S.KEPT, timezone.now()
    document.updated_by = _actor(actor)
    document.save(update_fields=["status", "disposed_at", "updated_by", "updated_at"])
    audit.log(actor=actor, action=events.KEPT, obj=document)
    events.emit(events.KEPT, **events.payload(document, actor))
    return document


def log_download(*, document: Document, version: DocumentVersion, actor) -> None:
    """A07 — Every download of a file is journaled (who, which version, when)."""
    audit.log(actor=actor, action="document.downloaded", obj=document, data={"version": version.number})


# ── Storage configuration (extension point `storage_providers`) ───────────────────────────
@transaction.atomic
def save_storage_config(*, actor, entity_id: int, provider: str, options: dict[str, Any],
                        secrets: dict[str, Any], activate: bool = True) -> StorageConfig:
    """Save the settings of a provider for the entity; blank secrets keep the stored ones.

    The connection is tested before activation: an entity never switches to a provider that
    cannot write. Secrets are encrypted; they are never returned by the API nor journaled.
    """
    from omni.core.secrets import encrypt_json
    ensure_perm(actor, perms.MANAGE_STORAGE, entity_id=entity_id)
    if provider not in storage.REGISTRY:
        raise ValidationError({"provider": [_("This storage provider is not installed.")]})
    spec = {f.name: f for f in storage.REGISTRY[provider].fields}
    config = StorageConfig.objects.select_for_update().filter(entity_id=entity_id, provider=provider).first() \
        or StorageConfig(entity_id=entity_id, provider=provider)
    kept = config.secrets if config.pk else {}
    clean_options = {k: str(v).strip() for k, v in options.items() if k in spec and not spec[k].secret}
    clean_secrets = {**kept, **{k: str(v) for k, v in secrets.items() if k in spec and spec[k].secret and str(v)}}
    missing = [n for n, f in spec.items() if f.required
               and not (clean_secrets.get(n) if f.secret else clean_options.get(n))]
    if missing:
        raise ValidationError({n: [_("This field is required.")] for n in missing})
    config.options, config.secrets_encrypted = clean_options, encrypt_json(clean_secrets)
    config.updated_by = _actor(actor)
    _run_check(config)
    if activate:
        if not config.last_check_ok:
            raise ValidationError({"__all__": [_("Connection test failed: %(error)s") % {"error": config.last_error}]})
        StorageConfig.objects.filter(entity_id=entity_id, is_active=True).exclude(pk=config.pk).update(is_active=False)
        config.is_active = True
    config.save()
    audit.log(actor=actor, action="storage.configured", obj=config,
              data={"provider": provider, "active": config.is_active, "options": sorted(clean_options)})
    return config


def _run_check(config: StorageConfig) -> None:
    try:
        config.provider_instance().check()
        config.last_check_ok, config.last_error = True, ""
    except storage.StorageError as e:
        config.last_check_ok, config.last_error = False, str(e)[:500]
    except Exception as e:  # noqa: BLE001 — any provider failure is reported, never raised to the user
        logger.exception("storage check failed for entity %s (%s)", config.entity_id, config.provider)
        config.last_check_ok, config.last_error = False, f"{type(e).__name__}: {e}"[:500]
    config.last_check_at = timezone.now()


def test_storage(*, actor, entity_id: int) -> StorageConfig | None:
    """Re-test the active provider (or the local disk when none is configured)."""
    ensure_perm(actor, perms.MANAGE_STORAGE, entity_id=entity_id)
    config = StorageConfig.objects.filter(entity_id=entity_id, is_active=True).first()
    if config is None:
        return None
    _run_check(config)
    config.save(update_fields=["last_check_ok", "last_error", "last_check_at"])
    return config


@transaction.atomic
def use_local_storage(*, actor, entity_id: int) -> None:
    """Go back to the built-in local disk for new files (older files stay where they are)."""
    ensure_perm(actor, perms.MANAGE_STORAGE, entity_id=entity_id)
    StorageConfig.objects.filter(entity_id=entity_id, is_active=True).update(is_active=False)
