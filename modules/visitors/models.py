"""135 Visitors (docs/04-classes.md): reception sites and the visit register."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel

USER = settings.AUTH_USER_MODEL


class VisitorSite(SectorModel):
    name = models.CharField(_("name"), max_length=120)
    address = models.CharField(_("address"), max_length=300)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["entity", "name"], name="visitors_site_name_uniq")]


class Visit(SectorModel):
    class Status(models.TextChoices):
        ON_SITE = "on_site", _("On site")
        CHECKED_OUT = "checked_out", _("Checked out")
        DENIED = "denied", _("Denied")
        CANCELLED = "cancelled", _("Cancelled")

    class IdType(models.TextChoices):
        NATIONAL_ID = "national_id", _("National identity card")
        PASSPORT = "passport", _("Passport")
        DRIVER_LICENSE = "driver_license", _("Driving licence")
        OTHER = "other", _("Other")

    site = models.ForeignKey(VisitorSite, on_delete=models.PROTECT, related_name="visits", verbose_name=_("site"))
    visitor = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("visitor"))
    visitor_name = models.CharField(_("visitor name"), max_length=160, blank=True, editable=False)
    company = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", verbose_name=_("company"))
    visitor_company = models.CharField(_("visitor company"), max_length=160, blank=True, editable=False)
    host = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+", verbose_name=_("host"))
    purpose = models.CharField(_("purpose"), max_length=200)
    arrived_at = models.DateTimeField(_("arrived at"), default=timezone.now)
    departed_at = models.DateTimeField(_("departed at"), null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=12, choices=Status.choices, default=Status.ON_SITE,
                              editable=False)
    badge_number = models.CharField(_("badge"), max_length=20, blank=True)
    companions = models.PositiveSmallIntegerField(_("companions"), default=0)
    vehicle_plate = models.CharField(_("vehicle plate"), max_length=20, blank=True)
    id_type = models.CharField(_("identity document"), max_length=16, choices=IdType.choices, blank=True)
    id_number = models.CharField(_("document number"), max_length=60, blank=True)
    notes = models.TextField(_("notes"), max_length=2000, blank=True)
    deny_reason = models.CharField(_("reason for denial"), max_length=500, blank=True, editable=False)
    cancel_reason = models.CharField(_("cancellation reason"), max_length=500, blank=True, editable=False)
    anonymized_at = models.DateTimeField(_("anonymised at"), null=True, blank=True, editable=False)

    class Meta:
        ordering = ["-arrived_at"]
        constraints = [
            models.UniqueConstraint(fields=["visitor"], condition=Q(status="on_site"), name="visitors_one_on_site"),
            models.UniqueConstraint(fields=["site", "badge_number"], condition=Q(status="on_site") & ~Q(badge_number=""),
                                    name="visitors_badge_on_site"),
            models.CheckConstraint(condition=Q(departed_at__isnull=True) | Q(departed_at__gte=models.F("arrived_at")),
                                   name="visitors_departed_after_arrived"),
        ]
        indexes = [models.Index(fields=["entity", "status"]), models.Index(fields=["site", "status"]),
                   models.Index(fields=["host", "status"]), models.Index(fields=["arrived_at"]),
                   models.Index(fields=["visitor", "arrived_at"])]
