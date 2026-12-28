"""Legal recovery of a collection case: formal notice, injunction, bailiff, judgment, enforcement."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money


class LegalCase(SectorModel):
    class Stage(models.TextChoices):
        NOTICE = "notice", _("Formal notice")
        INJUNCTION = "injunction", _("Injunction to pay")
        BAILIFF = "bailiff", _("With the bailiff")
        JUDGMENT = "judgment", _("Judgment")
        ENFORCEMENT = "enforcement", _("Enforcement")
        CLOSED = "closed", _("Closed")

    number = models.CharField(_("number"), max_length=30, blank=True, editable=False)
    case = models.OneToOneField("omni_collections.Case", on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("collection case"))
    claimed = money(_("amount claimed"))
    lawyer = models.CharField(_("lawyer"), max_length=150, blank=True)
    bailiff = models.CharField(_("bailiff"), max_length=150, blank=True)
    court = models.CharField(_("court"), max_length=150, blank=True)
    notice_on = models.DateField(_("notice sent on"), null=True, blank=True, editable=False)
    stage_on = models.DateField(_("stage since"), null=True, blank=True, editable=False)
    fees = money(_("fees"), editable=False)
    recovered = money(_("recovered"), editable=False)
    outcome = models.CharField(_("outcome"), max_length=300, blank=True, editable=False)
    stage = models.CharField(_("stage"), max_length=12, choices=Stage.choices, default=Stage.NOTICE)

    class Meta:
        ordering = ["-id"]


class Event(SectorModel):
    legal_case = models.ForeignKey(LegalCase, on_delete=models.CASCADE, related_name="events")
    date = models.DateField(_("date"))
    stage = models.CharField(_("stage"), max_length=12)
    note = models.CharField(_("note"), max_length=300)
    fee = money(_("fee"))
    recovered = money(_("amount recovered"))

    class Meta:
        ordering = ["date", "id"]
