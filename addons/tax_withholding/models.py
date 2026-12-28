"""Withholding taxes: rates, withholdings on supplier payments, certificates, monthly return."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money


class Rate(SectorModel):
    code = models.CharField(_("code"), max_length=20)
    name = models.CharField(_("name"), max_length=150)
    percent = models.DecimalField(_("rate (%)"), max_digits=6, decimal_places=3)
    account = models.CharField(_("account of the tax to pay"), max_length=20, default="4478")
    threshold = money(_("minimum base"))

    class Meta:
        ordering = ["code"]
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="wht_rate_uniq")]


class Withholding(SectorModel):
    class State(models.TextChoices):
        DRAFT = "draft", _("Draft")
        WITHHELD = "withheld", _("Withheld")
        DECLARED = "declared", _("Declared")
        CANCELLED = "cancelled", _("Cancelled")

    number = models.CharField(_("certificate number"), max_length=30, blank=True, editable=False)
    rate = models.ForeignKey(Rate, on_delete=models.PROTECT, related_name="+")
    supplier = models.CharField(_("beneficiary"), max_length=200)
    supplier_tax_id = models.CharField(_("beneficiary tax number"), max_length=30, blank=True)
    reference = models.CharField(_("invoice or payment"), max_length=60)
    date = models.DateField(_("date"))
    base = money(_("base"))
    amount = money(_("tax withheld"), editable=False)
    declaration = models.ForeignKey("Declaration", null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name="items", editable=False)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.DRAFT)

    class Meta:
        ordering = ["-date", "-id"]


class Declaration(SectorModel):
    class State(models.TextChoices):
        DRAFT = "draft", _("Draft")
        FILED = "filed", _("Filed")
        PAID = "paid", _("Paid")

    year = models.PositiveIntegerField(_("year"))
    month = models.PositiveSmallIntegerField(_("month"))
    total = money(_("total"), editable=False)
    count = models.PositiveIntegerField(_("withholdings"), default=0, editable=False)
    reference = models.CharField(_("filing reference"), max_length=60, blank=True)
    state = models.CharField(_("state"), max_length=8, choices=State.choices, default=State.DRAFT)

    class Meta:
        ordering = ["-year", "-month"]
        constraints = [models.UniqueConstraint(fields=["entity", "year", "month"], name="wht_decl_uniq")]
