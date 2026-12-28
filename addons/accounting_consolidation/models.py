"""Group consolidation: scope, ownership, method, run of a consolidated trial balance."""
from __future__ import annotations

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Group(SectorModel):
    name = models.CharField(_("name"), max_length=150)
    currency = models.CharField(_("presentation currency"), max_length=3, default="XAF")

    class Meta:
        ordering = ["name"]


class Member(SectorModel):
    class Method(models.TextChoices):
        FULL = "full", _("Full consolidation")
        PROPORTIONAL = "proportional", _("Proportional consolidation")
        EQUITY = "equity", _("Equity method")

    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name="members")
    company = models.ForeignKey("omni_core.Entity", on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("company"))
    ownership = models.DecimalField(_("ownership (%)"), max_digits=6, decimal_places=2, default=100,
                                    validators=[MinValueValidator(0), MaxValueValidator(100)])
    method = models.CharField(_("method"), max_length=12, choices=Method.choices, default=Method.FULL)

    class Meta:
        ordering = ["id"]
        constraints = [models.UniqueConstraint(fields=["group", "company"], name="conso_member_uniq")]


class Run(SectorModel):
    class State(models.TextChoices):
        DRAFT = "draft", _("Draft")
        DONE = "done", _("Computed")

    group = models.ForeignKey(Group, on_delete=models.PROTECT, related_name="runs")
    start = models.DateField(_("start"))
    end = models.DateField(_("end"))
    rows = models.JSONField(_("consolidated balance"), default=list, blank=True, editable=False)
    eliminated = models.JSONField(_("eliminations"), default=list, blank=True, editable=False)
    minority = models.DecimalField(_("non-controlling interests"), max_digits=20, decimal_places=2, default=0,
                                   editable=False)
    state = models.CharField(_("state"), max_length=8, choices=State.choices, default=State.DRAFT)

    class Meta:
        ordering = ["-end"]
