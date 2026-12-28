"""Financial analysis add-on of Accounting (25): imported trial balances (a client's or another
entity's books) analysed like the entity's own ledger."""

from __future__ import annotations

from decimal import Decimal

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, currency

MONEY = dict(max_digits=20, decimal_places=2, default=Decimal("0"))


class BalanceImport(VModel):
    """A trial balance received from outside (CSV account;label;debit;credit), year N and optionally N-1."""

    name = models.CharField(_("company or file"), max_length=150)
    period_end = models.DateField(_("closing date"))
    currency = currency()
    notes = models.TextField(_("notes"), blank=True)

    class Meta:
        ordering = ["-period_end"]

    def __str__(self) -> str:
        return f"{self.name} {self.period_end:%Y}"


class BalanceImportLine(VModel):
    balance = models.ForeignKey(BalanceImport, on_delete=models.CASCADE, related_name="lines")
    account = models.CharField(_("account"), max_length=20)
    label = models.CharField(_("label"), max_length=200, blank=True)
    debit = models.DecimalField(_("debit N"), **MONEY)
    credit = models.DecimalField(_("credit N"), **MONEY)
    previous_debit = models.DecimalField(_("debit N-1"), **MONEY)
    previous_credit = models.DecimalField(_("credit N-1"), **MONEY)

    class Meta:
        ordering = ["account"]
