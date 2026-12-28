"""Lockout / tagout: isolation of energies, check by another person, personal padlocks, release."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Lockout(SectorModel):
    class State(models.TextChoices):
        REQUESTED = "requested", _("Requested")
        ISOLATED = "isolated", _("Isolated")
        VERIFIED = "verified", _("Checked, work allowed")
        RELEASED = "released", _("Released")

    number = models.CharField(_("number"), max_length=30, blank=True, editable=False)
    equipment = models.CharField(_("equipment"), max_length=200)
    zone = models.ForeignKey("omni_ohs.Zone", null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    energies = models.CharField(_("energies"), max_length=200, help_text="electric, pneumatic, hydraulic…")
    reason = models.CharField(_("work to do"), max_length=300)
    isolated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name="+",
                                    editable=False)
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name="+",
                                    editable=False)
    isolated_at = models.DateTimeField(_("isolated at"), null=True, editable=False)
    verified_at = models.DateTimeField(_("checked at"), null=True, editable=False)
    released_at = models.DateTimeField(_("released at"), null=True, editable=False)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.REQUESTED)

    class Meta:
        ordering = ["-id"]


class Lock(SectorModel):
    lockout = models.ForeignKey(Lockout, on_delete=models.CASCADE, related_name="locks")
    holder = models.ForeignKey("omni_hr.Employee", on_delete=models.PROTECT, related_name="+")
    tag = models.CharField(_("padlock number"), max_length=30)
    placed_at = models.DateTimeField(_("placed at"), auto_now_add=True)
    removed_at = models.DateTimeField(_("removed at"), null=True, blank=True, editable=False)

    class Meta:
        ordering = ["placed_at"]
