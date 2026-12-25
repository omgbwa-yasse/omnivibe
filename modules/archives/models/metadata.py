"""Metadata of folders and documents (pattern T2, after Shelve: RecordType, MetadataDefinition,
RecordTypeMetadataProfile, ReferenceList / ReferenceValue).

- A domain of values (ValueDomain) is a closed list of values a metadata field may take.
- A metadata field (MetadataField) has a data type and, for « list », a domain of values.
- A type (RecordType) is a folder type or a document type; its profile (TypeField) says which fields it carries,
  required or not, visible, read-only, default value and order.
- A folder (Folder) belongs to a heading of the filing plan; digital documents are attached to it."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import Entity, OmniModel

from .archive import FilingNode


class ValueDomain(models.Model):
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    code = models.SlugField(_("code"), max_length=50)
    name = models.CharField(_("name"), max_length=100)
    description = models.TextField(_("description"), blank=True)
    is_system = models.BooleanField(_("system"), default=False)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("domain of values")
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="archives_domain_code")]

    def __str__(self) -> str:
        return self.name


class DomainValue(models.Model):
    domain = models.ForeignKey(ValueDomain, on_delete=models.CASCADE, related_name="values")
    code = models.CharField(_("code"), max_length=50)
    label = models.CharField(_("value"), max_length=190)
    description = models.CharField(_("description"), max_length=255, blank=True)
    order = models.PositiveIntegerField(_("order"), default=0)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("value")
        ordering = ["order", "label"]
        constraints = [models.UniqueConstraint(fields=["domain", "code"], name="archives_domain_value_code")]

    def __str__(self) -> str:
        return self.label


class MetadataField(models.Model):
    class DataType(models.TextChoices):
        TEXT = "text", _("Text")
        LONG_TEXT = "long_text", _("Long text")
        INTEGER = "integer", _("Integer")
        DECIMAL = "decimal", _("Decimal")
        DATE = "date", _("Date")
        BOOLEAN = "boolean", _("Yes / no")
        LIST = "list", _("List (domain of values)")
        EMAIL = "email", _("Email")
        URL = "url", _("Link")

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    code = models.SlugField(_("code"), max_length=50)
    name = models.CharField(_("name"), max_length=100)
    description = models.TextField(_("help"), blank=True)
    data_type = models.CharField(_("data type"), max_length=12, choices=DataType.choices, default=DataType.TEXT)
    domain = models.ForeignKey(ValueDomain, null=True, blank=True, on_delete=models.PROTECT, related_name="fields",
                               verbose_name=_("domain of values"))
    max_length = models.PositiveIntegerField(_("maximum length"), null=True, blank=True)
    searchable = models.BooleanField(_("searchable"), default=True)
    is_system = models.BooleanField(_("system"), default=False)
    order = models.PositiveIntegerField(_("order"), default=0)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("metadata field")
        ordering = ["order", "name"]
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="archives_metadata_code")]

    def __str__(self) -> str:
        return self.name


class RecordType(models.Model):
    class Kind(models.TextChoices):
        FOLDER = "folder", _("Folder type")
        DOCUMENT = "document", _("Document type")

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices)
    code = models.SlugField(_("code"), max_length=50)
    name = models.CharField(_("name"), max_length=150)
    description = models.TextField(_("description"), blank=True)
    code_prefix = models.CharField(_("reference prefix"), max_length=20, blank=True)
    # Like Shelve: each type is a value of its domain (FOLDER_TYPES or DOCUMENT_TYPES).
    domain = models.ForeignKey(ValueDomain, null=True, blank=True, on_delete=models.SET_NULL, related_name="types",
                               verbose_name=_("domain of values"))
    is_system = models.BooleanField(_("system"), default=False)
    default_node = models.ForeignKey(FilingNode, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                                     verbose_name=_("default heading"))
    # Folder type: the document types its folders accept (none: all).
    document_types = models.ManyToManyField("self", symmetrical=False, blank=True, related_name="folder_types",
                                            verbose_name=_("document types accepted"))
    fields = models.ManyToManyField(MetadataField, through="TypeField", related_name="types", blank=True)
    order = models.PositiveIntegerField(_("order"), default=0)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("folder or document type")
        ordering = ["kind", "order", "name"]
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="archives_record_type_code")]

    def __str__(self) -> str:
        return self.name


class TypeField(models.Model):
    """Profile of a type: one metadata field it carries and how."""
    record_type = models.ForeignKey(RecordType, on_delete=models.CASCADE, related_name="profile")
    field = models.ForeignKey(MetadataField, on_delete=models.PROTECT, related_name="profiles")
    mandatory = models.BooleanField(_("required"), default=False)
    visible = models.BooleanField(_("visible"), default=True)
    readonly = models.BooleanField(_("read-only"), default=False)
    default_value = models.CharField(_("default value"), max_length=255, blank=True)
    group = models.CharField(_("group"), max_length=100, blank=True)
    order = models.PositiveIntegerField(_("order"), default=0)

    class Meta:
        ordering = ["order", "id"]
        constraints = [models.UniqueConstraint(fields=["record_type", "field"], name="archives_type_field_once")]

    def __str__(self) -> str:
        return f"{self.record_type} · {self.field}"


class Folder(OmniModel):
    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        CLOSED = "closed", _("Closed")

    reference = models.CharField(_("reference"), max_length=60, blank=True)
    title = models.CharField(_("title"), max_length=255)
    folder_type = models.ForeignKey(RecordType, null=True, blank=True, on_delete=models.PROTECT, related_name="folders",
                                    verbose_name=_("folder type"))
    node = models.ForeignKey(FilingNode, on_delete=models.PROTECT, related_name="folders",
                             verbose_name=_("filing heading"))
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="children",
                               verbose_name=_("parent folder"))
    metadata = models.JSONField(_("metadata"), default=dict, blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OPEN)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                              related_name="+")
    producer = models.ForeignKey("omni_core.Unit", null=True, blank=True, on_delete=models.SET_NULL,
                                 related_name="+", verbose_name=_("producer"))

    class Meta:
        verbose_name = _("folder")
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["entity", "node"]), models.Index(fields=["entity", "status"])]

    def __str__(self) -> str:
        return self.title
