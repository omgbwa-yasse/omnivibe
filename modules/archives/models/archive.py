"""Filing plan and documents (docs/06-classes.md). Writes go through `services.archive`."""
from __future__ import annotations

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.core.models import Entity, OmniModel


class RetentionRule(models.Model):
    """An entry of the retention schedule, kept apart from the filing plan and shared by many headings:
    how long a record is kept, what happens then, and the legal text that requires it."""

    class FinalAction(models.TextChoices):
        DESTROY = "destroy", _("Destroy")
        KEEP = "keep", _("Keep permanently")
        REVIEW = "review", _("Review")

    entity = models.ForeignKey(Entity, on_delete=models.PROTECT, related_name="+")
    code = models.CharField(_("rule code"), max_length=30)
    title = models.CharField(_("title"), max_length=200)
    retention_years = models.PositiveIntegerField(_("retention (years)"), validators=[MinValueValidator(0)])
    final_action = models.CharField(_("final action"), max_length=10, choices=FinalAction.choices)
    legal_reference = models.CharField(_("legal reference"), max_length=255, blank=True,
                                       help_text=_("Law, decree, article or internal rule that sets this period."))
    legal_text = models.TextField(_("text cited"), blank=True,
                                  help_text=_("Extract of the legal text, or link to it."))
    notes = models.TextField(_("notes"), blank=True)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("retention rule")
        verbose_name_plural = _("retention schedule")
        ordering = ["code"]
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="uniq_retention_code")]

    def __str__(self) -> str:
        return f"{self.code} {self.title}"


class FilingNode(models.Model):
    """A heading of the filing plan. Its retention rule is optional and comes from the retention schedule;
    a heading without one follows the rule of its nearest parent."""

    FinalAction = RetentionRule.FinalAction  # kept for callers of the former field

    entity = models.ForeignKey(Entity, on_delete=models.PROTECT, related_name="+")
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="children",
                               verbose_name=_("parent heading"))
    code = models.CharField(_("classification code"), max_length=30)
    title = models.CharField(_("title"), max_length=200)
    retention_rule = models.ForeignKey(RetentionRule, null=True, blank=True, on_delete=models.PROTECT,
                                       related_name="nodes", verbose_name=_("retention rule"))
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("filing plan heading")
        ordering = ["code"]
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="uniq_filing_code")]

    def __str__(self) -> str:
        return f"{self.code} {self.title}"

    @property
    def effective_rule(self) -> RetentionRule | None:
        """Own rule, else the nearest parent's (a rule set on a heading covers its whole branch)."""
        node, seen = self, set()
        while node is not None and node.pk not in seen:
            if node.retention_rule_id:
                return node.retention_rule
            seen.add(node.pk)
            node = node.parent
        return None

    @property
    def inherited_rule(self) -> bool:
        return not self.retention_rule_id and self.effective_rule is not None

    @property
    def has_rule(self) -> bool:
        return self.effective_rule is not None


class Document(OmniModel):
    class Status(models.TextChoices):
        ACTIVE = "active", _("Active")
        CLOSED = "closed", _("Closed")
        DESTROYED = "destroyed", _("Destroyed")
        KEPT = "kept", _("Kept permanently")

    title = models.CharField(_("title"), max_length=255)
    node = models.ForeignKey(FilingNode, on_delete=models.PROTECT, related_name="documents",
                             verbose_name=_("filing heading"))
    document_date = models.DateField(_("document date"), null=True, blank=True)
    confidential = models.BooleanField(_("confidential"), default=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.ACTIVE,
                              editable=False)
    closed_at = models.DateTimeField(_("closed at"), null=True, blank=True, editable=False)
    disposal_due_on = models.DateField(_("final action due on"), null=True, blank=True, editable=False)
    # Rule of the schedule in force when the document was closed (a later change of the schedule does not move it).
    retention_rule = models.ForeignKey(RetentionRule, null=True, blank=True, on_delete=models.PROTECT,
                                       related_name="documents", editable=False, verbose_name=_("retention rule"))
    disposed_at = models.DateTimeField(_("final action done at"), null=True, blank=True, editable=False)
    disposal_reason = models.TextField(_("reason"), blank=True, editable=False)
    # Object of another module the document belongs to (e.g. a mail), without a foreign key.
    source_type = models.CharField(max_length=60, blank=True, editable=False)
    source_id = models.CharField(max_length=64, blank=True, editable=False)
    source_label = models.CharField(max_length=120, blank=True, editable=False)
    # Folder it is attached to, its type and the metadata of that type's profile (models/metadata.py).
    folder = models.ForeignKey("omni_archives.Folder", null=True, blank=True, on_delete=models.PROTECT,
                               related_name="documents", verbose_name=_("folder"))
    doc_type = models.ForeignKey("omni_archives.RecordType", null=True, blank=True, on_delete=models.PROTECT,
                                 related_name="documents", verbose_name=_("document type"))
    metadata = models.JSONField(_("metadata"), default=dict, blank=True)
    # Producer: the unit of the organisation chart that produces the document (archival « service producteur »).
    producer = models.ForeignKey("omni_core.Unit", null=True, blank=True, on_delete=models.SET_NULL,
                                 related_name="+", verbose_name=_("producer"))

    class Meta:
        verbose_name = _("document")
        verbose_name_plural = _("documents")
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(condition=~Q(status="destroyed") | ~Q(disposal_reason=""),
                                   name="document_destroyed_has_reason"),
        ]
        indexes = [
            models.Index(fields=["entity", "status"]),
            models.Index(fields=["entity", "node"]),
            models.Index(fields=["entity", "disposal_due_on"]),
            models.Index(fields=["entity", "source_type", "source_id"]),
        ]

    def __str__(self) -> str:
        return self.title


def version_path(instance, filename: str) -> str:  # pragma: no cover
    """Kept only because migration 0001 references it (the FileField was removed in 0002)."""
    return f"archives/{instance.document.entity_id}/{instance.document_id}/v{instance.number}"


def version_key(document: Document, number: int) -> str:
    """Opaque logical key: the original name never becomes a path."""
    return f"archives/{document.entity_id}/{document.pk}/v{number}"


class DocumentVersion(models.Model):
    document = models.ForeignKey(Document, on_delete=models.PROTECT, related_name="versions")
    number = models.PositiveIntegerField()
    # Where the content lives: provider name + its reference (path, object key, file id…).
    # Emptied when the document is destroyed; the checksum stays as proof.
    provider = models.CharField(max_length=30, default="local")
    storage_ref = models.CharField(max_length=500, blank=True)
    filename = models.CharField(max_length=255)
    mime_type = models.CharField(max_length=100)
    size = models.PositiveBigIntegerField()
    sha256 = models.CharField(max_length=64)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name="+")

    class Meta:
        ordering = ["-number"]
        constraints = [models.UniqueConstraint(fields=["document", "number"], name="uniq_document_version")]

    def __str__(self) -> str:
        return f"{self.document_id} v{self.number}"

    @property
    def available(self) -> bool:
        return bool(self.storage_ref)


class StorageConfig(models.Model):
    """Storage provider of an entity (one row per provider used; one active at a time).

    Older rows stay so files written with a previous provider remain readable.
    Credentials are encrypted (omni.core.secrets) and never returned by the API.
    """
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    provider = models.CharField(_("provider"), max_length=30)
    options = models.JSONField(default=dict, blank=True)
    secrets_encrypted = models.TextField(blank=True)
    is_active = models.BooleanField(default=False)
    last_check_at = models.DateTimeField(null=True, blank=True)
    last_check_ok = models.BooleanField(null=True)
    last_error = models.CharField(max_length=500, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name="+")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["entity", "provider"], name="uniq_storage_provider"),
            models.UniqueConstraint(fields=["entity"], condition=Q(is_active=True), name="one_active_storage"),
        ]

    def __str__(self) -> str:
        return f"{self.entity_id} {self.provider}{' (active)' if self.is_active else ''}"

    @property
    def secrets(self) -> dict:
        from omni.core.secrets import decrypt_json
        return decrypt_json(self.secrets_encrypted)

    def provider_instance(self):
        from ..storage import build
        return build(self.provider, self.options, self.secrets)
