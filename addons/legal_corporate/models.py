"""Corporate secretariat: meetings of the bodies, resolutions, corporate offices, register of securities."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Meeting(SectorModel):
    class Body(models.TextChoices):
        AGO = "ago", _("Ordinary general meeting")
        AGE = "age", _("Extraordinary general meeting")
        BOARD = "board", _("Board of directors")

    class State(models.TextChoices):
        CONVENED = "convened", _("Convened")
        HELD = "held", _("Held")
        MINUTES = "minutes", _("Minutes signed")
        CANCELLED = "cancelled", _("Cancelled")

    number = models.CharField(_("number"), max_length=30, blank=True, editable=False)
    body = models.CharField(_("body"), max_length=6, choices=Body.choices, default=Body.AGO)
    date = models.DateField(_("date"))
    place = models.CharField(_("place"), max_length=200, blank=True)
    convened_on = models.DateField(_("convened on"))
    agenda = models.TextField(_("agenda"))
    present_shares = models.PositiveBigIntegerField(_("shares present or represented"), default=0, editable=False)
    present_members = models.PositiveSmallIntegerField(_("directors present"), default=0, editable=False)
    quorum_reached = models.BooleanField(_("quorum reached"), default=False, editable=False)
    minutes = models.TextField(_("minutes"), blank=True, editable=False)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.CONVENED)

    class Meta:
        ordering = ["-date"]


class Resolution(SectorModel):
    meeting = models.ForeignKey(Meeting, on_delete=models.CASCADE, related_name="resolutions")
    order = models.PositiveSmallIntegerField(_("number"), default=1)
    text = models.TextField(_("text"))
    votes_for = models.PositiveBigIntegerField(_("for"), default=0)
    votes_against = models.PositiveBigIntegerField(_("against"), default=0)
    abstentions = models.PositiveBigIntegerField(_("abstentions"), default=0)
    adopted = models.BooleanField(_("adopted"), default=False, editable=False)

    class Meta:
        ordering = ["meeting", "order"]


class Office(SectorModel):
    person = models.CharField(_("person"), max_length=200)
    role = models.CharField(_("office"), max_length=120, help_text="PCA, DG, administrateur, commissaire aux comptes…")
    body = models.CharField(_("body"), max_length=6, choices=Meeting.Body.choices, default=Meeting.Body.BOARD)
    starts_on = models.DateField(_("from"))
    ends_on = models.DateField(_("until"), null=True, blank=True)
    appointed_by = models.ForeignKey(Meeting, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                                     verbose_name=_("appointed by"))

    class Meta:
        ordering = ["role", "-starts_on"]


class Holder(SectorModel):
    name = models.CharField(_("name"), max_length=200)
    tax_id = models.CharField(_("tax number"), max_length=30, blank=True)
    shares = models.PositiveBigIntegerField(_("shares held"), default=0, editable=False)

    class Meta:
        ordering = ["name"]


class Movement(SectorModel):
    class Kind(models.TextChoices):
        ISSUE = "issue", _("Issue (subscription)")
        TRANSFER = "transfer", _("Transfer")
        CANCEL = "cancel", _("Cancellation")

    number = models.CharField(_("number"), max_length=30, blank=True, editable=False)
    kind = models.CharField(_("kind"), max_length=8, choices=Kind.choices)
    date = models.DateField(_("date"))
    from_holder = models.ForeignKey(Holder, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                    verbose_name=_("from"))
    to_holder = models.ForeignKey(Holder, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                  verbose_name=_("to"))
    shares = models.PositiveBigIntegerField(_("shares"))
    price = models.DecimalField(_("price per share"), max_digits=14, decimal_places=2, default=0)
    approved_by = models.ForeignKey(Meeting, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                                    verbose_name=_("approval (if required)"))

    class Meta:
        ordering = ["date", "id"]
