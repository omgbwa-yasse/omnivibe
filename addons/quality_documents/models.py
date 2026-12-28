"""Document control (ISO 9001 § 7.5): codified documents, versions checked and approved, distribution, reading."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel

USER = settings.AUTH_USER_MODEL


class Document(SectorModel):
    class Kind(models.TextChoices):
        MANUAL = "manual", _("Quality manual")
        PROCEDURE = "procedure", _("Procedure")
        INSTRUCTION = "instruction", _("Work instruction")
        FORM = "form", _("Form")
        POLICY = "policy", _("Policy")

    code = models.CharField(_("code"), max_length=40)
    title = models.CharField(_("title"), max_length=200)
    kind = models.CharField(_("kind"), max_length=12, choices=Kind.choices, default=Kind.PROCEDURE)
    process = models.ForeignKey("omni_quality.Process", null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="+", verbose_name=_("process"))
    owner = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+", verbose_name=_("owner"))
    readers = models.ManyToManyField(USER, blank=True, related_name="+", verbose_name=_("must read it"))
    review_months = models.PositiveSmallIntegerField(_("review every (months)"), default=24)
    current = models.ForeignKey("Version", null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                                editable=False, verbose_name=_("version in force"))
    review_due_on = models.DateField(_("review due on"), null=True, blank=True, editable=False)

    class Meta:
        ordering = ["code"]
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="quality_doc_code_uniq")]


class Version(SectorModel):
    class State(models.TextChoices):
        DRAFT = "draft", _("Draft")
        TO_APPROVE = "to_approve", _("Checked, to approve")
        IN_FORCE = "in_force", _("In force")
        OBSOLETE = "obsolete", _("Obsolete")
        REJECTED = "rejected", _("Rejected")

    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="versions")
    number = models.PositiveSmallIntegerField(_("version"), default=0, editable=False)
    changes = models.TextField(_("what changes"))
    file = models.FileField(_("file"), upload_to="quality_documents/", blank=True)
    content = models.TextField(_("content"), blank=True)
    author = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+", verbose_name=_("author"))
    checked_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                   editable=False, verbose_name=_("checked by"))
    approved_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                    editable=False, verbose_name=_("approved by"))
    approved_on = models.DateField(_("in force since"), null=True, blank=True, editable=False)
    state = models.CharField(_("state"), max_length=12, choices=State.choices, default=State.DRAFT)

    class Meta:
        ordering = ["document", "-number"]


class Reading(SectorModel):
    version = models.ForeignKey(Version, on_delete=models.CASCADE, related_name="readings")
    user = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="+", verbose_name=_("reader"))
    at = models.DateTimeField(_("read on"), auto_now_add=True)

    class Meta:
        ordering = ["-at"]
        constraints = [models.UniqueConstraint(fields=["version", "user"], name="quality_doc_read_uniq")]
