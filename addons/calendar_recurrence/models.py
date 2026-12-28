"""Recurring events: an RRULE on a first event, its exceptions and the occurrences created in the calendar."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Series(SectorModel):
    class State(models.TextChoices):
        ACTIVE = "active", _("Active")
        ENDED = "ended", _("Ended")

    event = models.OneToOneField("omni_calendar.Event", on_delete=models.CASCADE, related_name="+",
                                 verbose_name=_("first event"))
    rrule = models.CharField(_("rule (RRULE)"), max_length=300,
                             help_text="ex. FREQ=WEEKLY;INTERVAL=1;BYDAY=MO,WE;COUNT=20")
    exdates = models.JSONField(_("excluded dates"), default=list, blank=True, help_text="[\"2026-12-25\", …]")
    generated_until = models.DateTimeField(_("created up to"), null=True, blank=True, editable=False)
    state = models.CharField(_("state"), max_length=8, choices=State.choices, default=State.ACTIVE, editable=False)

    class Meta:
        verbose_name_plural = _("series")
        ordering = ["-id"]


class Occurrence(SectorModel):
    series = models.ForeignKey(Series, on_delete=models.CASCADE, related_name="occurrences")
    start = models.DateTimeField(_("start"))
    event = models.ForeignKey("omni_calendar.Event", null=True, blank=True, on_delete=models.SET_NULL,
                              related_name="+", verbose_name=_("event"))
    skipped = models.CharField(_("not created because"), max_length=300, blank=True)

    class Meta:
        ordering = ["start"]
        constraints = [models.UniqueConstraint(fields=["series", "start"], name="cal_rec_occ_uniq")]
