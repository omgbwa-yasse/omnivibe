"""Provisions of legal matters posted to the books."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Posting(SectorModel):
    class State(models.TextChoices):
        POSTED = "posted", _("Posted")
        FAILED = "failed", _("Failed")

    matter = models.ForeignKey("omni_legal.Matter", on_delete=models.PROTECT, related_name="+",
                               verbose_name=_("matter"))
    date = models.DateField(_("date"))
    previous = models.DecimalField(_("previous provision"), max_digits=16, decimal_places=2)
    provision = models.DecimalField(_("new provision"), max_digits=16, decimal_places=2)
    amount = models.DecimalField(_("amount posted"), max_digits=16, decimal_places=2,
                                 help_text="> 0 allocation, < 0 reversal")
    entry_id = models.CharField(_("entry"), max_length=40, blank=True)
    state = models.CharField(_("state"), max_length=8, choices=State.choices, default=State.POSTED)
    error = models.CharField(_("error"), max_length=300, blank=True)

    class Meta:
        ordering = ["-date", "-id"]
