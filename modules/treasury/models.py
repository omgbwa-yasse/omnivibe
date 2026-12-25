"""Module 27 — treasury: bank, cash and mobile money accounts, movements, internal transfers, statements and
reconciliation, cash counts, forecasts. Works without accounting (link by the add-on treasury_accounting_link)."""
from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.core.models import OmniModel, OmniReferenceModel, Unit

MONEY: dict[str, Any] = {"max_digits": 20, "decimal_places": 4}


class CashAccount(OmniModel):
    class Kind(models.TextChoices):
        BANK = "bank", _("Bank account")
        CASH = "cash", _("Cash register")
        MOBILE = "mobile_money", _("Mobile money wallet")

    code = models.SlugField(_("code"), max_length=20)
    name = models.CharField(_("name"), max_length=120)
    kind = models.CharField(_("kind"), max_length=15, choices=Kind.choices)
    currency = models.CharField(_("currency"), max_length=3, help_text="ISO 4217")
    institution = models.CharField(_("bank or operator"), max_length=120, blank=True)
    account_number = models.CharField(_("account number or IBAN"), max_length=64, blank=True)
    unit = models.ForeignKey(Unit, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                             verbose_name=_("unit in charge"))
    ledger_account = models.CharField(_("accounting account"), max_length=20, blank=True,
                                      help_text=_("Used by the accounting link add-on."))
    opening_balance = models.DecimalField(_("opening balance"), default=Decimal(0), **MONEY)
    opening_date = models.DateField(_("opening date"))
    overdraft_limit = models.DecimalField(_("authorised overdraft"), default=Decimal(0), **MONEY)
    closed_at = models.DateTimeField(_("closed at"), null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("treasury account")
        ordering = ["code"]
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="cashaccount_uniq_code"),
                       models.CheckConstraint(condition=Q(overdraft_limit__gte=0), name="cashaccount_overdraft")]

    def __str__(self) -> str:
        return self.name

    @property
    def is_active(self) -> bool:
        return self.closed_at is None


class MovementCategory(OmniReferenceModel):
    """Reference list: customer receipts, supplier payments, salaries, taxes, bank fees…"""
    account_code = models.CharField(_("counterpart account"), max_length=20, blank=True)

    class Meta(OmniReferenceModel.Meta):
        verbose_name = _("movement category")
        verbose_name_plural = _("movement categories")

    def in_use(self) -> bool:
        return self.movements.exists()


class InternalTransfer(OmniModel):
    class State(models.TextChoices):
        PENDING = "pending", _("Awaiting approval")
        DONE = "done", _("Done")
        REJECTED = "rejected", _("Rejected")

    source = models.ForeignKey(CashAccount, on_delete=models.PROTECT, related_name="+", verbose_name=_("from"))
    target = models.ForeignKey(CashAccount, on_delete=models.PROTECT, related_name="+", verbose_name=_("to"))
    date = models.DateField(_("date"))
    amount = models.DecimalField(_("amount"), **MONEY)
    target_amount = models.DecimalField(_("amount received"), **MONEY)
    label = models.CharField(_("label"), max_length=200)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.PENDING)
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                   related_name="+")
    decided_at = models.DateTimeField(null=True, blank=True)
    reason = models.CharField(_("reason"), max_length=300, blank=True)

    class Meta:
        verbose_name = _("internal transfer")
        ordering = ["-date"]
        constraints = [models.CheckConstraint(condition=Q(amount__gt=0), name="transfer_positive")]


class CashMovement(OmniModel):
    class State(models.TextChoices):
        RECORDED = "recorded", _("Recorded")
        CANCELLED = "cancelled", _("Cancelled")

    account = models.ForeignKey(CashAccount, on_delete=models.PROTECT, related_name="movements")
    date = models.DateField(_("date"))
    amount = models.DecimalField(_("amount"), help_text=_("Positive: money in. Negative: money out."), **MONEY)
    label = models.CharField(_("label"), max_length=200)
    category = models.ForeignKey(MovementCategory, null=True, blank=True, on_delete=models.PROTECT,
                                 related_name="movements", verbose_name=_("category"))
    counterparty = models.CharField(_("counterparty"), max_length=200, blank=True)
    reference = models.CharField(_("reference"), max_length=100, blank=True)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.RECORDED)
    transfer = models.ForeignKey(InternalTransfer, null=True, blank=True, on_delete=models.PROTECT,
                                 related_name="movements")
    source = models.CharField(_("source module"), max_length=40, blank=True)
    source_ref = models.CharField(_("source reference"), max_length=100, blank=True)
    reconciled_at = models.DateTimeField(_("reconciled at"), null=True, blank=True, editable=False)
    cancel_reason = models.CharField(_("cancellation reason"), max_length=300, blank=True)

    class Meta:
        verbose_name = _("treasury movement")
        ordering = ["-date", "-created_at"]
        constraints = [models.CheckConstraint(condition=~Q(amount=0), name="movement_not_zero")]
        indexes = [models.Index(fields=["account", "date"], name="movement_account_date"),
                   models.Index(fields=["source", "source_ref"], name="movement_source")]


class BankStatement(OmniModel):
    class Format(models.TextChoices):
        CSV = "csv", "CSV"
        OFX = "ofx", "OFX"
        MANUAL = "manual", _("Manual")

    account = models.ForeignKey(CashAccount, on_delete=models.PROTECT, related_name="statements")
    date = models.DateField(_("statement date"))
    start_balance = models.DecimalField(_("start balance"), null=True, blank=True, **MONEY)
    end_balance = models.DecimalField(_("end balance"), null=True, blank=True, **MONEY)
    file_name = models.CharField(_("file"), max_length=200, blank=True)
    format = models.CharField(_("format"), max_length=10, choices=Format.choices)

    class Meta:
        verbose_name = _("bank statement")
        ordering = ["-date"]


class StatementLine(models.Model):
    statement = models.ForeignKey(BankStatement, on_delete=models.CASCADE, related_name="lines")
    account = models.ForeignKey(CashAccount, on_delete=models.PROTECT, related_name="+")
    date = models.DateField(_("date"))
    amount = models.DecimalField(_("amount"), **MONEY)
    label = models.CharField(_("label"), max_length=300)
    reference = models.CharField(_("reference"), max_length=100, blank=True)
    external_id = models.CharField(_("bank identifier"), max_length=100)
    movement = models.OneToOneField(CashMovement, null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name="statement_line")

    class Meta:
        verbose_name = _("statement line")
        ordering = ["date", "id"]
        constraints = [models.UniqueConstraint(fields=["account", "external_id"], name="stline_uniq_bank_id")]

    def __str__(self) -> str:
        return f"{self.date} {self.amount} {self.label}"


class MatchingRule(OmniModel):
    """Unmatched statement lines whose label contains `contains` become movements of `category`."""
    contains = models.CharField(_("label contains"), max_length=100)
    category = models.ForeignKey(MovementCategory, on_delete=models.PROTECT, related_name="+")
    counterparty = models.CharField(_("counterparty"), max_length=200, blank=True)
    account = models.ForeignKey(CashAccount, null=True, blank=True, on_delete=models.CASCADE, related_name="+",
                                help_text=_("Empty: every account."))
    is_active = models.BooleanField(default=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        verbose_name = _("matching rule")
        ordering = ["order", "contains"]


class CashCount(OmniModel):
    """End-of-day cash count: counted against expected, the difference is recorded with its reason."""
    account = models.ForeignKey(CashAccount, on_delete=models.PROTECT, related_name="counts")
    date = models.DateField(_("date"))
    expected = models.DecimalField(_("expected balance"), **MONEY)
    counted = models.DecimalField(_("counted"), **MONEY)
    difference = models.DecimalField(_("difference"), **MONEY)
    reason = models.CharField(_("reason of the difference"), max_length=300, blank=True)
    adjustment = models.OneToOneField(CashMovement, null=True, blank=True, on_delete=models.PROTECT,
                                      related_name="+")

    class Meta:
        verbose_name = _("cash count")
        ordering = ["-date"]


class CashCountLine(models.Model):
    count = models.ForeignKey(CashCount, on_delete=models.CASCADE, related_name="lines")
    denomination = models.DecimalField(_("denomination"), max_digits=12, decimal_places=4)
    quantity = models.PositiveIntegerField(_("quantity"))

    def __str__(self) -> str:
        return f"{self.quantity} × {self.denomination}"


class ForecastItem(OmniModel):
    """Expected receipt or payment (manual, or sent by another module)."""
    account = models.ForeignKey(CashAccount, null=True, blank=True, on_delete=models.CASCADE, related_name="+")
    date = models.DateField(_("expected date"))
    amount = models.DecimalField(_("amount"), **MONEY)
    label = models.CharField(_("label"), max_length=200)
    source = models.CharField(_("source module"), max_length=40, blank=True)
    source_ref = models.CharField(_("source reference"), max_length=100, blank=True)
    done = models.BooleanField(_("done"), default=False)

    class Meta:
        verbose_name = _("forecast item")
        ordering = ["date"]
