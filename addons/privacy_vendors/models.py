"""Processors (sub-contractors handling personal data): data processing agreements, transfers, security reviews."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Vendor(SectorModel):
    class State(models.TextChoices):
        PENDING = "pending", _("Under review")
        APPROVED = "approved", _("Approved")
        SUSPENDED = "suspended", _("Suspended")
        ENDED = "ended", _("Relationship ended")

    name = models.CharField(_("name"), max_length=200)
    service = models.CharField(_("service provided"), max_length=300)
    country = models.CharField(_("country of processing"), max_length=2, default="CM")
    contact_email = models.EmailField(_("privacy contact"), blank=True)
    processings = models.ManyToManyField("omni_privacy.Processing", blank=True, related_name="+",
                                         verbose_name=_("processings entrusted"))
    dpa_signed_on = models.DateField(_("agreement signed on"), null=True, blank=True)
    dpa_ends_on = models.DateField(_("agreement ends on"), null=True, blank=True)
    dpa_reference = models.CharField(_("agreement reference"), max_length=120, blank=True)
    safeguard = models.CharField(_("transfer safeguard"), max_length=300, blank=True,
                                 help_text="clauses types, décision d'adéquation, autorisation de l'autorité…")
    sub_processors = models.TextField(_("sub-processors"), blank=True)
    next_review_on = models.DateField(_("next security review"), null=True, blank=True)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.PENDING)

    class Meta:
        ordering = ["name"]


class Review(SectorModel):
    class Verdict(models.TextChoices):
        OK = "ok", _("Satisfactory")
        RESERVES = "reserves", _("With reservations")
        KO = "ko", _("Unsatisfactory")

    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE, related_name="reviews")
    date = models.DateField(_("date"))
    questionnaire = models.JSONField(_("answers"), default=dict, blank=True)
    verdict = models.CharField(_("verdict"), max_length=10, choices=Verdict.choices)
    findings = models.TextField(_("findings"), blank=True)

    class Meta:
        ordering = ["-date"]
