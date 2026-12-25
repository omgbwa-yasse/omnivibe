"""Module 81 — modules built in Studio: definitions, records, rules, packages (docs/06)."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import Entity


class StudioModule(models.Model):
    """SD01 — a module created in Studio (code prefixed x_), or installed from a package."""

    class Origin(models.TextChoices):
        LOCAL = "local", _("Created here")
        PACKAGE = "package", _("Installed from a package")

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    code = models.SlugField(max_length=50)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=40, default="Blocks")
    version = models.CharField(max_length=20, default="0.1.0")
    license = models.CharField(max_length=40, default="LGPL-3.0-or-later")
    author = models.CharField(max_length=100, blank=True)
    origin = models.CharField(max_length=10, choices=Origin.choices, default=Origin.LOCAL)
    package_fingerprint = models.CharField(max_length=64, blank=True)      # publisher key of an installed package
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="studio_module_uniq")]

    def __str__(self) -> str:
        return self.name


class ObjectDefinition(models.Model):
    """SD02 — a kind of record (« Défunt », « Parcelle »); `extends` = native object it complements (read only)."""

    module = models.ForeignKey(StudioModule, on_delete=models.CASCADE, related_name="object_defs")
    code = models.SlugField(max_length=50)
    name = models.CharField(max_length=100)
    name_plural = models.CharField(max_length=100, blank=True)
    extends = models.CharField(max_length=80, blank=True)       # e.g. "omni_contacts.contact"
    title_field = models.CharField(max_length=50, blank=True)
    number_prefix = models.CharField(max_length=10, blank=True)
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "code"]
        constraints = [models.UniqueConstraint(fields=["module", "code"], name="studio_object_uniq")]

    def __str__(self) -> str:
        return self.name

    def perm(self, action: str) -> str:
        """Permission codename in the core engine: studio.<module>.<object>.<action>."""
        return f"studio.{self.module.code}.{self.code}.{action}"


class FieldDefinition(models.Model):
    class Type(models.TextChoices):
        TEXT = "text", _("Text")
        LONG_TEXT = "long_text", _("Long text")
        INTEGER = "integer", _("Integer")
        DECIMAL = "decimal", _("Decimal")
        MONEY = "money", _("Amount")
        DATE = "date", _("Date")
        BOOLEAN = "boolean", _("Yes / no")
        CHOICE = "choice", _("Choice")
        MULTICHOICE = "multichoice", _("Multiple choice")
        RELATION = "relation", _("Link")
        FORMULA = "formula", _("Formula")
        EMAIL = "email", _("Email")
        PHONE = "phone", _("Phone")

    object = models.ForeignKey(ObjectDefinition, on_delete=models.CASCADE, related_name="fields")
    code = models.SlugField(max_length=50)
    label = models.CharField(max_length=100)
    type = models.CharField(max_length=12, choices=Type.choices)
    required = models.BooleanField(default=False)
    default = models.JSONField(null=True, blank=True)
    choices = models.JSONField(default=list, blank=True)        # [{"code": "a", "label": "A"}]
    target = models.CharField(max_length=80, blank=True)        # object code of the module, or native "app.model"
    formula = models.CharField(max_length=500, blank=True)
    searchable = models.BooleanField(default=False)
    is_personal = models.BooleanField(default=False)
    show_in_list = models.BooleanField(default=True)
    order = models.PositiveSmallIntegerField(default=0)
    is_archived = models.BooleanField(default=False)

    class Meta:
        ordering = ["order", "pk"]
        constraints = [models.UniqueConstraint(fields=["object", "code"], name="studio_field_uniq")]

    def __str__(self) -> str:
        return self.label


class RuleDefinition(models.Model):
    """SD07 — « when … if … then … » on the records of one object of the module."""

    class Trigger(models.TextChoices):
        CREATE = "create", _("On creation")
        UPDATE = "update", _("On change")
        SAVE = "save", _("On creation or change")

    object = models.ForeignKey(ObjectDefinition, on_delete=models.CASCADE, related_name="rules")
    name = models.CharField(max_length=100)
    trigger = models.CharField(max_length=10, choices=Trigger.choices, default=Trigger.SAVE)
    condition = models.CharField(max_length=500, blank=True)
    actions = models.JSONField(default=list)   # [{"type": "set_field"|"notify"|"create_record"|"reject", …}]
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "pk"]

    def __str__(self) -> str:
        return self.name


class StudioRecord(models.Model):
    """SD05 — one record of a Studio object (data validated against the field definitions)."""

    object = models.ForeignKey(ObjectDefinition, on_delete=models.PROTECT, related_name="records")
    entity = models.ForeignKey(Entity, on_delete=models.PROTECT, related_name="+")
    number = models.CharField(max_length=30, blank=True)
    parent_id = models.CharField(max_length=64, blank=True, db_index=True)   # native record for an extension
    data = models.JSONField(default=dict)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    archived_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["object", "entity"], name="studio_record_obj_entity")]

    def __str__(self) -> str:
        return self.number or str(self.pk)


class RuleRun(models.Model):
    rule = models.ForeignKey(RuleDefinition, on_delete=models.CASCADE, related_name="runs")
    record = models.ForeignKey(StudioRecord, null=True, on_delete=models.SET_NULL, related_name="+")
    ok = models.BooleanField(default=True)
    message = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.rule} {'ok' if self.ok else 'ko'}"


class PublisherKey(models.Model):
    """Ed25519 key of this installation as a publisher (private key encrypted)."""

    public_key = models.TextField()
    private_encrypted = models.TextField()
    fingerprint = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return self.fingerprint[:16]


class StudioPackage(models.Model):
    """SD09 — a signed, versioned export of a module; moderated before public publication."""

    class Status(models.TextChoices):
        DRAFT = "draft", _("Packaged")
        SUBMITTED = "submitted", _("Submitted for review")
        PUBLISHED = "published", _("Published")
        REJECTED = "rejected", _("Rejected")

    module = models.ForeignKey(StudioModule, null=True, on_delete=models.SET_NULL, related_name="packages")
    code = models.SlugField(max_length=50)
    name = models.CharField(max_length=100)
    version = models.CharField(max_length=20)
    license = models.CharField(max_length=40)
    content = models.JSONField()                                 # signed document (definition + signature)
    checksum = models.CharField(max_length=64)
    fingerprint = models.CharField(max_length=64)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    notes = models.TextField(blank=True)
    review_comment = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name="+")
    published_at = models.DateTimeField(null=True, blank=True)
    installs = models.PositiveIntegerField(default=0)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["code", "version", "fingerprint"], name="studio_package_uniq")]

    def __str__(self) -> str:
        return f"{self.code} {self.version}"
