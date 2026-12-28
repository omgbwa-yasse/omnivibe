"""IFRS restatement: local accounts mapped to IFRS lines, restatement adjustments, IFRS statement."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class IfrsLine(SectorModel):
    class Statement(models.TextChoices):
        POSITION = "position", _("Statement of financial position")
        PROFIT = "profit", _("Statement of profit or loss")

    code = models.CharField(_("code"), max_length=20)
    name = models.CharField(_("name"), max_length=200)
    statement = models.CharField(_("statement"), max_length=10, choices=Statement.choices)
    order = models.PositiveIntegerField(_("order"), default=0)

    class Meta:
        ordering = ["statement", "order", "code"]
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="ifrs_line_uniq")]


class Mapping(SectorModel):
    prefix = models.CharField(_("local account prefix"), max_length=20)
    line = models.ForeignKey(IfrsLine, on_delete=models.CASCADE, related_name="mappings")

    class Meta:
        ordering = ["prefix"]
        constraints = [models.UniqueConstraint(fields=["entity", "prefix"], name="ifrs_map_uniq")]


class Adjustment(SectorModel):
    """A restatement (IFRS 16 leases, IAS 19 benefits, IFRS 9 impairment…): two IFRS lines, one amount."""
    year_end = models.DateField(_("year end"))
    standard = models.CharField(_("standard"), max_length=20, help_text="IFRS 16, IAS 19…")
    label = models.CharField(_("label"), max_length=200)
    debit_line = models.ForeignKey(IfrsLine, on_delete=models.PROTECT, related_name="+", verbose_name=_("debit"))
    credit_line = models.ForeignKey(IfrsLine, on_delete=models.PROTECT, related_name="+", verbose_name=_("credit"))
    amount = models.DecimalField(_("amount"), max_digits=20, decimal_places=2)

    class Meta:
        ordering = ["-year_end", "id"]


class Report(SectorModel):
    class State(models.TextChoices):
        DRAFT = "draft", _("Draft")
        DONE = "done", _("Computed")

    start = models.DateField(_("start"))
    end = models.DateField(_("end"))
    rows = models.JSONField(_("IFRS lines"), default=list, blank=True, editable=False)
    unmapped = models.JSONField(_("accounts without IFRS line"), default=list, blank=True, editable=False)
    state = models.CharField(_("state"), max_length=8, choices=State.choices, default=State.DRAFT)

    class Meta:
        ordering = ["-end"]
