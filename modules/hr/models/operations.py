"""Documents of the file, checklists, delegated scopes, register snapshots, alerts (SD06, SD09, SD11–SD13)."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import OmniModel, Unit

from .employee import Employee
from .reference import ChecklistTemplate, DocumentType


class EmployeeDocument(OmniModel):
    """Pattern T12: private file, served by the API after a right check."""
    class Status(models.TextChoices):
        VALID = "valid", _("Valid")
        REPLACED = "replaced", _("Replaced")
        DELETED = "deleted", _("In the bin")

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="documents")
    document_type = models.ForeignKey(DocumentType, on_delete=models.PROTECT, verbose_name=_("type"))
    file = models.FileField(upload_to="hr/documents/%Y/%m/")
    original_name = models.CharField(max_length=200, editable=False)
    size = models.PositiveIntegerField(default=0, editable=False)
    content_type = models.CharField(max_length=100, blank=True, editable=False)
    reference = models.CharField(_("number"), max_length=60, blank=True)
    issued_on = models.DateField(_("issued on"), null=True, blank=True)
    expires_on = models.DateField(_("expires on"), null=True, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.VALID, editable=False)
    replaced_by = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, editable=False)
    deleted_at = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("document")
        ordering = ["document_type__order", "-created_at"]
        indexes = [models.Index(fields=["employee", "status"]), models.Index(fields=["entity", "expires_on"])]

    def __str__(self) -> str:
        return f"{self.document_type} — {self.employee}"


class ChecklistRun(OmniModel):
    class Status(models.TextChoices):
        OPEN = "open", _("In progress")
        DONE = "done", _("Done")

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="checklists")
    template = models.ForeignKey(ChecklistTemplate, on_delete=models.PROTECT)
    kind = models.CharField(max_length=12, choices=ChecklistTemplate.Kind.choices)
    reference_date = models.DateField()
    status = models.CharField(max_length=6, choices=Status.choices, default=Status.OPEN, editable=False)

    class Meta:
        verbose_name = _("checklist")
        ordering = ["-reference_date"]


class ChecklistItem(models.Model):
    run = models.ForeignKey(ChecklistRun, on_delete=models.CASCADE, related_name="items")
    code = models.CharField(max_length=40, blank=True)
    label = models.CharField(max_length=200)
    due_on = models.DateField(null=True, blank=True)
    done_on = models.DateField(null=True, blank=True)
    done_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+")
    note = models.CharField(max_length=200, blank=True)
    task_id = models.CharField(max_length=64, blank=True, help_text="tasks.Task id when module 12 is installed")
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self) -> str:
        return self.label


class HrScope(OmniModel):
    """Delegated management (F20): an HR officer manages the employees of these units."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="hr_scopes")
    unit = models.ForeignKey(Unit, on_delete=models.CASCADE, related_name="+")
    include_children = models.BooleanField(_("with sub-units"), default=True)
    valid_from = models.DateField(_("from"), null=True, blank=True)
    valid_until = models.DateField(_("until"), null=True, blank=True)

    class Meta:
        verbose_name = _("delegated HR scope")
        constraints = [models.UniqueConstraint(fields=["user", "unit"], name="hr_scope_unique")]


class RegisterSnapshot(OmniModel):
    """Frozen staff register (F17): content and SHA-256 digest never change."""
    as_of = models.DateField()
    content = models.JSONField(editable=False)
    digest = models.CharField(max_length=64, editable=False)

    class Meta:
        verbose_name = _("frozen staff register")
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValueError("A frozen register cannot be changed.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("A frozen register cannot be deleted.")


class AlertSent(models.Model):
    """RG27: one alert per (object, kind, threshold)."""
    entity_id = models.BigIntegerField()
    kind = models.CharField(max_length=40)
    object_id = models.CharField(max_length=64)
    key = models.CharField(max_length=40)
    sent_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["kind", "object_id", "key"], name="hr_alert_once")]
