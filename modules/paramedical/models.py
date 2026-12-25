"""Paramedical practice (module 109: physiotherapy, psychology, nutrition…): client files, session packages,
sessions (done, no-show, cancelled) with consumption of the package or billing of the session."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, money


class Discipline(VReference):
    session_price = money("price of a session")
    session_minutes = models.PositiveSmallIntegerField(_("session length (minutes)"), default=45)

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="para_discipline_code")]


class ClientFile(VModel):
    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("person"))
    discipline = models.ForeignKey(Discipline, on_delete=models.PROTECT, related_name="files")
    referred_by = models.CharField(_("referred by"), max_length=150, blank=True)
    goals = models.TextField(_("goals"), blank=True)
    notes = models.TextField(_("confidential notes"), blank=True)
    opened_on = models.DateField(_("opened on"))
    closed_on = models.DateField(_("closed on"), null=True, blank=True)

    class Meta:
        ordering = ["-opened_on"]

    def __str__(self) -> str:
        return f"{self.contact} — {self.discipline}"


class Package(VModel):
    file = models.ForeignKey(ClientFile, on_delete=models.PROTECT, related_name="packages")
    sessions = models.PositiveSmallIntegerField(_("sessions included"))
    used = models.PositiveSmallIntegerField(_("sessions used"), default=0, editable=False)
    price = money("package price")
    valid_until = models.DateField(_("valid until"), null=True, blank=True)
    invoice = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", editable=False)

    class Meta:
        ordering = ["-id"]

    def __str__(self) -> str:
        return f"{self.file} ({self.used}/{self.sessions})"


class Session(VModel):
    class Status(models.TextChoices):
        PLANNED = "planned", _("Planned")
        DONE = "done", _("Done")
        NO_SHOW = "no_show", _("Missed without notice")
        CANCELLED = "cancelled", _("Cancelled in time")

    FINAL = ("done", "no_show", "cancelled")
    file = models.ForeignKey(ClientFile, on_delete=models.PROTECT, related_name="session_set")
    starts_at = models.DateTimeField(_("starts at"))
    practitioner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                     related_name="+", verbose_name=_("practitioner"))
    report = models.TextField(_("session report"), blank=True)
    package = models.ForeignKey(Package, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                editable=False)
    invoice = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PLANNED,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        ordering = ["-starts_at"]
