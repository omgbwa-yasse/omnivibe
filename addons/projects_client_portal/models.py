"""What a client sees of a project on the portal, and the deliverables they approve."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Access(SectorModel):
    project = models.ForeignKey("omni_projects.Project", on_delete=models.CASCADE, related_name="+",
                                verbose_name=_("project"))
    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.CASCADE, related_name="+",
                                verbose_name=_("client contact"))
    can_approve = models.BooleanField(_("approves deliverables"), default=True)

    class Meta:
        ordering = ["project", "contact"]
        constraints = [models.UniqueConstraint(fields=["project", "contact"], name="proj_portal_access_uniq")]


class Deliverable(SectorModel):
    class State(models.TextChoices):
        DRAFT = "draft", _("Being prepared")
        SUBMITTED = "submitted", _("Submitted to the client")
        APPROVED = "approved", _("Approved by the client")
        CHANGES = "changes", _("Changes requested")

    project = models.ForeignKey("omni_projects.Project", on_delete=models.CASCADE, related_name="+",
                                verbose_name=_("project"))
    milestone = models.ForeignKey("omni_projects.Milestone", null=True, blank=True, on_delete=models.SET_NULL,
                                  related_name="+", verbose_name=_("milestone"))
    title = models.CharField(_("title"), max_length=200)
    description = models.TextField(_("description"), blank=True)
    file = models.FileField(_("file"), upload_to="projects_client_portal/", blank=True)
    link = models.URLField(_("link"), blank=True)
    version = models.PositiveSmallIntegerField(_("version"), default=1, editable=False)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.DRAFT, editable=False)
    answered_by = models.CharField(_("answered by"), max_length=200, blank=True, editable=False)
    answered_at = models.DateTimeField(_("answered at"), null=True, blank=True, editable=False)
    client_comment = models.TextField(_("client comment"), blank=True, editable=False)

    class Meta:
        ordering = ["project", "-id"]
