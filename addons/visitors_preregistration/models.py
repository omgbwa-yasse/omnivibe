"""Visitors announced in advance by their host."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Invitation(SectorModel):
    class State(models.TextChoices):
        EXPECTED = "expected", _("Expected")
        ARRIVED = "arrived", _("Arrived")
        CANCELLED = "cancelled", _("Cancelled")
        EXPIRED = "expired", _("Expired (no show)")

    site = models.ForeignKey("omni_visitors.VisitorSite", on_delete=models.PROTECT, related_name="+",
                             verbose_name=_("site"))
    host = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
                             verbose_name=_("host"))
    visitor = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", verbose_name=_("visitor (known contact)"))
    name = models.CharField(_("visitor name"), max_length=160, blank=True)
    company_name = models.CharField(_("company"), max_length=160, blank=True)
    email = models.EmailField(_("e-mail"), blank=True)
    phone = models.CharField(_("phone"), max_length=30, blank=True)
    expected_on = models.DateField(_("expected on"))
    expected_time = models.TimeField(_("at"), null=True, blank=True)
    purpose = models.CharField(_("purpose"), max_length=200)
    companions = models.PositiveSmallIntegerField(_("companions"), default=0)
    token = models.CharField(_("invitation code"), max_length=40, unique=True, editable=False)
    visit = models.OneToOneField("omni_visitors.Visit", null=True, blank=True, on_delete=models.SET_NULL,
                                 related_name="+", editable=False, verbose_name=_("visit"))
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.EXPECTED)

    class Meta:
        ordering = ["expected_on", "expected_time"]
