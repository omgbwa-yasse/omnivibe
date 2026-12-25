"""Module 26 — tax engine: taxes with dated rates, groups, tax regimes of partners and substitutions.

Country rules are data (country packs, omni.core.packs); this module only computes.
"""
from __future__ import annotations

from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.core.models import EntityScopedModel, OmniModel, OmniReferenceModel


class Jurisdiction(OmniReferenceModel):
    """Country, region, state, county or city levying a tax (hierarchical)."""
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="children")
    country = models.CharField(_("country"), max_length=2, help_text="ISO 3166-1 alpha-2")

    class Meta(OmniReferenceModel.Meta):
        verbose_name = _("tax jurisdiction")
        verbose_name_plural = _("tax jurisdictions")

    def in_use(self) -> bool:
        return self.taxes.exists() or self.children.exists()


class TaxRegime(OmniReferenceModel):
    """Tax situation of a partner: liable, exempt, export, reverse charge…"""

    class Meta(OmniReferenceModel.Meta):
        verbose_name = _("tax regime")
        verbose_name_plural = _("tax regimes")

    def in_use(self) -> bool:
        return self.mappings.exists()


class Tax(OmniModel):
    class Kind(models.TextChoices):
        PERCENT = "percent", _("Percentage of the base")
        PERCENT_OF_TAX = "percent_of_tax", _("Percentage of the previous tax")
        FIXED = "fixed", _("Fixed amount per unit")

    class Scope(models.TextChoices):
        SALE = "sale", _("Sales")
        PURCHASE = "purchase", _("Purchases")
        BOTH = "both", _("Sales and purchases")

    code = models.SlugField(_("code"), max_length=40)
    name = models.CharField(_("name"), max_length=120)
    labels = models.JSONField(_("translations"), default=dict, blank=True)
    kind = models.CharField(_("calculation"), max_length=20, choices=Kind.choices, default=Kind.PERCENT)
    scope = models.CharField(_("used on"), max_length=10, choices=Scope.choices, default=Scope.BOTH)
    cascade = models.BooleanField(_("included in the base of the next taxes"), default=False)
    withholding = models.BooleanField(_("withheld at source"), default=False,
                                      help_text=_("The amount is deducted from the total instead of added."))
    jurisdiction = models.ForeignKey(Jurisdiction, null=True, blank=True, on_delete=models.PROTECT,
                                     related_name="taxes", verbose_name=_("jurisdiction"))
    account_sale = models.CharField(_("account on sales"), max_length=20, blank=True)
    account_purchase = models.CharField(_("account on purchases"), max_length=20, blank=True)
    report_tag = models.CharField(_("declaration box"), max_length=40, blank=True)
    archived_at = models.DateTimeField(_("archived at"), null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("tax")
        verbose_name_plural = _("taxes")
        ordering = ["code"]
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="tax_uniq_code")]

    def __str__(self) -> str:
        return self.name

    @property
    def is_active(self) -> bool:
        return self.archived_at is None


class TaxRate(models.Model):
    """Rate (percent) or amount (fixed) valid on a period. Rates are never edited once used: add a new one."""
    tax = models.ForeignKey(Tax, on_delete=models.CASCADE, related_name="rates")
    value = models.DecimalField(_("rate or amount"), max_digits=14, decimal_places=6)
    valid_from = models.DateField(_("valid from"))
    valid_until = models.DateField(_("valid until"), null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("tax rate")
        ordering = ["tax", "valid_from"]
        constraints = [
            models.UniqueConstraint(fields=["tax", "valid_from"], name="taxrate_uniq_start"),
            models.CheckConstraint(condition=Q(valid_until__isnull=True) | Q(valid_until__gte=models.F("valid_from")),
                                   name="taxrate_dates_ordered"),
        ]

    def __str__(self) -> str:
        return f"{self.value} ({self.valid_from})"


class TaxGroup(OmniModel):
    """Ordered set of taxes chosen on a document line (e.g. VAT + municipal surcharge)."""
    code = models.SlugField(_("code"), max_length=40)
    name = models.CharField(_("name"), max_length=120)
    taxes = models.ManyToManyField(Tax, through="TaxGroupItem", related_name="groups")
    archived_at = models.DateTimeField(_("archived at"), null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("tax group")
        verbose_name_plural = _("tax groups")
        ordering = ["code"]
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="taxgroup_uniq_code")]

    def __str__(self) -> str:
        return self.name


class TaxGroupItem(models.Model):
    group = models.ForeignKey(TaxGroup, on_delete=models.CASCADE, related_name="items")
    tax = models.ForeignKey(Tax, on_delete=models.PROTECT, related_name="+")
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["group", "order"]
        constraints = [models.UniqueConstraint(fields=["group", "tax"], name="taxgroupitem_uniq")]

    def __str__(self) -> str:
        return f"{self.group_id}:{self.tax_id}"


class TaxMapping(EntityScopedModel):
    """Substitution for a regime: `source` is replaced by `target`, or removed when target is empty."""
    regime = models.ForeignKey(TaxRegime, on_delete=models.CASCADE, related_name="mappings")
    source = models.ForeignKey(Tax, on_delete=models.CASCADE, related_name="+")
    target = models.ForeignKey(Tax, null=True, blank=True, on_delete=models.PROTECT, related_name="+")

    class Meta:
        verbose_name = _("tax substitution")
        constraints = [models.UniqueConstraint(fields=["regime", "source"], name="taxmapping_uniq")]
