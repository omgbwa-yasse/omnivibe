"""Module 119 — analytic accounting: axes, hierarchical sections, distribution rules and analytic lines.

An analytic line is the share of one posted journal line (module 25) given to one section of one axis. Lines are
created when an entry is posted (rules or manual allocation) and mirrored when it is reversed; they are never
edited by hand, only re-allocated as a whole (RG04).
"""
from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.core.models import EntityScopedModel, OmniModel, OmniReferenceModel, Unit

MONEY: dict[str, Any] = {"max_digits": 20, "decimal_places": 4}


class Axis(OmniReferenceModel):
    """Reference list: cost centres, projects, sites, activities… Each axis is distributed independently."""
    mandatory = models.BooleanField(_("every income and expense line must be distributed"), default=False)

    class Meta(OmniReferenceModel.Meta):
        verbose_name = _("analytic axis")
        verbose_name_plural = _("analytic axes")


class Section(OmniModel):
    axis = models.ForeignKey(Axis, on_delete=models.PROTECT, related_name="sections")
    code = models.SlugField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=150)
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="children",
                               verbose_name=_("parent section"))
    unit = models.ForeignKey(Unit, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                             verbose_name=_("unit in charge"))
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("analytic section")
        ordering = ["axis", "code"]
        constraints = [models.UniqueConstraint(fields=["axis", "code"], name="analytic_section_uniq_code")]

    def __str__(self) -> str:
        return f"{self.code} {self.name}"


class DistributionRule(OmniModel):
    """F04 — accounts whose number starts with `account_prefix` are split between sections of one axis."""
    axis = models.ForeignKey(Axis, on_delete=models.PROTECT, related_name="rules")
    name = models.CharField(_("name"), max_length=150)
    account_prefix = models.CharField(_("accounts starting with"), max_length=20)
    journal_code = models.CharField(_("only for the journal"), max_length=20, blank=True)
    priority = models.PositiveSmallIntegerField(_("priority"), default=10,
                                                help_text=_("The rule with the longest prefix wins, then the lowest "
                                                            "priority number."))
    starts_on = models.DateField(_("from"), null=True, blank=True)
    ends_on = models.DateField(_("until"), null=True, blank=True)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("distribution rule")
        ordering = ["axis", "-account_prefix", "priority"]

    def __str__(self) -> str:
        return self.name


class RuleShare(models.Model):
    rule = models.ForeignKey(DistributionRule, on_delete=models.CASCADE, related_name="shares")
    section = models.ForeignKey(Section, on_delete=models.PROTECT, related_name="+")
    percent = models.DecimalField(_("percentage"), max_digits=7, decimal_places=4)

    class Meta:
        verbose_name = _("rule share")
        constraints = [models.CheckConstraint(condition=Q(percent__gt=0) & Q(percent__lte=100),
                                              name="analytic_share_percent"),
                       models.UniqueConstraint(fields=["rule", "section"], name="analytic_share_uniq")]

    def __str__(self) -> str:
        return f"{self.section_id} {self.percent} %"


class AnalyticLine(EntityScopedModel):
    class Source(models.TextChoices):
        RULE = "rule", _("Distribution rule")
        MANUAL = "manual", _("Manual allocation")
        SUSPENSE = "suspense", _("Suspense section")
        REVERSAL = "reversal", _("Reversal")

    axis = models.ForeignKey(Axis, on_delete=models.PROTECT, related_name="lines")
    section = models.ForeignKey(Section, on_delete=models.PROTECT, related_name="lines")
    date = models.DateField(_("date"))
    amount = models.DecimalField(_("amount"), help_text=_("Signed: debit positive, credit negative."), **MONEY)
    account_code = models.CharField(_("account"), max_length=20)
    account_kind = models.CharField(_("account kind"), max_length=12, blank=True)
    label = models.CharField(_("label"), max_length=200, blank=True)
    entry_id = models.UUIDField(_("journal entry"), db_index=True)
    entry_number = models.CharField(_("entry number"), max_length=40, blank=True)
    journal_line_id = models.BigIntegerField(_("journal line"), db_index=True)
    percent = models.DecimalField(_("percentage"), max_digits=7, decimal_places=4, default=Decimal(100))
    source = models.CharField(_("source"), max_length=10, choices=Source.choices)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="+")

    class Meta:
        verbose_name = _("analytic line")
        ordering = ["-date", "id"]
        indexes = [models.Index(fields=["entity", "axis", "date"], name="analytic_line_axis_date"),
                   models.Index(fields=["section", "date"], name="analytic_line_section_date")]

    def __str__(self) -> str:
        return f"{self.section_id} {self.amount}"
