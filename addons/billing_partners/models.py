"""Reseller partners of the subscription billing: accounts brought, commission on paid invoices, statements."""
from __future__ import annotations

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money


class Partner(SectorModel):
    name = models.CharField(_("name"), max_length=150)
    email = models.EmailField(_("email"), blank=True)
    commission_percent = models.DecimalField(_("commission (%)"), max_digits=5, decimal_places=2, default=20,
                                             validators=[MinValueValidator(0), MaxValueValidator(100)])
    months = models.PositiveSmallIntegerField(_("months paid per account (0 = always)"), default=12)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        ordering = ["name"]


class PartnerAccount(SectorModel):
    partner = models.ForeignKey(Partner, on_delete=models.CASCADE, related_name="accounts")
    account = models.OneToOneField("omni_cloud_billing.BillingAccount", on_delete=models.PROTECT, related_name="+",
                                   verbose_name=_("customer account"))
    since = models.DateField(_("since"))

    class Meta:
        ordering = ["-since"]


class Statement(SectorModel):
    class State(models.TextChoices):
        DRAFT = "draft", _("Draft")
        PAID = "paid", _("Paid")

    partner = models.ForeignKey(Partner, on_delete=models.PROTECT, related_name="statements")
    total = money(_("total"), editable=False)
    reference = models.CharField(_("payment reference"), max_length=60, blank=True)
    state = models.CharField(_("state"), max_length=6, choices=State.choices, default=State.DRAFT)

    class Meta:
        ordering = ["-id"]


class Commission(SectorModel):
    partner = models.ForeignKey(Partner, on_delete=models.PROTECT, related_name="commissions", editable=False)
    invoice = models.OneToOneField("omni_cloud_billing.Invoice", on_delete=models.PROTECT, related_name="+",
                                   editable=False)
    base = money(_("invoice total excluding tax"), editable=False)
    amount = money(_("commission"), editable=False)
    statement = models.ForeignKey(Statement, null=True, blank=True, on_delete=models.SET_NULL,
                                  related_name="commissions", editable=False)

    class Meta:
        ordering = ["-id"]
