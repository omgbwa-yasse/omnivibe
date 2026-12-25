"""Module 25 — multi-framework double-entry accounting.

Ledger (one per framework) → accounts, journals, fiscal years and periods → entries and lines.
A posted entry is never modified (AUDCIF irreversibility): it is corrected by a reversal entry.
"""
from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.core.models import EntityScopedModel, OmniModel

MONEY: dict[str, Any] = {"max_digits": 20, "decimal_places": 4, "default": Decimal(0)}


class Ledger(OmniModel):
    """A set of books under one framework (SYSCOHADA, PCG, IFRS, US GAAP…)."""
    code = models.SlugField(_("code"), max_length=20)
    name = models.CharField(_("name"), max_length=120)
    framework = models.CharField(_("accounting framework"), max_length=40)
    currency = models.CharField(_("currency"), max_length=3, help_text="ISO 4217")
    is_primary = models.BooleanField(_("primary ledger"), default=True)

    class Meta:
        verbose_name = _("ledger")
        ordering = ["-is_primary", "code"]
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="ledger_uniq_code")]

    def __str__(self) -> str:
        return self.name


class Account(OmniModel):
    class Kind(models.TextChoices):
        ASSET = "asset", _("Asset")
        LIABILITY = "liability", _("Liability")
        EQUITY = "equity", _("Equity")
        INCOME = "income", _("Income")
        EXPENSE = "expense", _("Expense")
        OFF_BALANCE = "off_balance", _("Off-balance sheet")

    class Nature(models.TextChoices):
        RECEIVABLE = "receivable", _("Customers")
        PAYABLE = "payable", _("Suppliers and other payables")
        BANK = "bank", _("Bank")
        CASH = "cash", _("Cash")
        TAX = "tax", _("Tax")
        TRANSFER = "transfer", _("Internal transfers")
        OTHER = "other", _("Other")

    ledger = models.ForeignKey(Ledger, on_delete=models.PROTECT, related_name="accounts")
    code = models.CharField(_("account number"), max_length=20)
    name = models.CharField(_("name"), max_length=200)
    kind = models.CharField(_("kind"), max_length=12, choices=Kind.choices)
    nature = models.CharField(_("nature"), max_length=12, choices=Nature.choices, default=Nature.OTHER)
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="children")
    reconcilable = models.BooleanField(_("matched (lettering)"), default=False)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("account")
        ordering = ["ledger", "code"]
        constraints = [models.UniqueConstraint(fields=["ledger", "code"], name="account_uniq_code")]

    def __str__(self) -> str:
        return f"{self.code} {self.name}"

    @property
    def needs_partner(self) -> bool:
        return self.nature in (self.Nature.RECEIVABLE, self.Nature.PAYABLE)


class Journal(OmniModel):
    class Kind(models.TextChoices):
        SALE = "sale", _("Sales")
        PURCHASE = "purchase", _("Purchases")
        BANK = "bank", _("Bank")
        CASH = "cash", _("Cash")
        GENERAL = "general", _("Miscellaneous operations")
        OPENING = "opening", _("Opening balances")

    ledger = models.ForeignKey(Ledger, on_delete=models.PROTECT, related_name="journals")
    code = models.CharField(_("code"), max_length=10)
    name = models.CharField(_("name"), max_length=120)
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices)
    default_account = models.ForeignKey(Account, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("journal")
        ordering = ["ledger", "code"]
        constraints = [models.UniqueConstraint(fields=["ledger", "code"], name="journal_uniq_code")]

    def __str__(self) -> str:
        return f"{self.code} {self.name}"


class FiscalYear(OmniModel):
    class State(models.TextChoices):
        OPEN = "open", _("Open")
        CLOSED = "closed", _("Closed")

    ledger = models.ForeignKey(Ledger, on_delete=models.PROTECT, related_name="fiscal_years")
    name = models.CharField(_("name"), max_length=40)
    start = models.DateField(_("start"))
    end = models.DateField(_("end"))
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.OPEN)
    closed_at = models.DateTimeField(null=True, blank=True, editable=False)
    closed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                  related_name="+", editable=False)

    class Meta:
        verbose_name = _("fiscal year")
        ordering = ["ledger", "start"]
        constraints = [models.CheckConstraint(condition=Q(end__gt=models.F("start")), name="fiscalyear_dates")]

    def __str__(self) -> str:
        return self.name


class Period(models.Model):
    class State(models.TextChoices):
        OPEN = "open", _("Open")
        CLOSED = "closed", _("Closed")

    fiscal_year = models.ForeignKey(FiscalYear, on_delete=models.CASCADE, related_name="periods")
    start = models.DateField(_("start"))
    end = models.DateField(_("end"))
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.OPEN)

    class Meta:
        verbose_name = _("period")
        ordering = ["fiscal_year", "start"]

    def __str__(self) -> str:
        return f"{self.start:%Y-%m}"


class Reconciliation(EntityScopedModel):
    """Lettering: a set of lines of one account whose balance is zero."""
    code = models.CharField(_("matching code"), max_length=20)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name="+")

    class Meta:
        verbose_name = _("matching")


class JournalEntry(OmniModel):
    class State(models.TextChoices):
        DRAFT = "draft", _("Draft")
        POSTED = "posted", _("Posted")

    class Kind(models.TextChoices):
        NORMAL = "normal", _("Normal")
        OPENING = "opening", _("Opening balances")
        CLOSING = "closing", _("Year-end closing")
        REVALUATION = "revaluation", _("Currency revaluation")

    ledger = models.ForeignKey(Ledger, on_delete=models.PROTECT, related_name="entries")
    journal = models.ForeignKey(Journal, on_delete=models.PROTECT, related_name="entries")
    period = models.ForeignKey(Period, on_delete=models.PROTECT, related_name="entries")
    number = models.CharField(_("number"), max_length=40, blank=True)
    date = models.DateField(_("date"))
    label = models.CharField(_("label"), max_length=200)
    reference = models.CharField(_("supporting document"), max_length=100, blank=True)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.DRAFT)
    kind = models.CharField(_("kind"), max_length=12, choices=Kind.choices, default=Kind.NORMAL)
    currency = models.CharField(_("currency"), max_length=3)
    rate = models.DecimalField(_("exchange rate"), max_digits=20, decimal_places=10, default=Decimal(1),
                               help_text=_("Value of one unit of the document currency in the ledger currency."))
    source = models.CharField(_("source module"), max_length=40, blank=True)
    source_ref = models.CharField(_("source reference"), max_length=100, blank=True)
    reversal_of = models.OneToOneField("self", null=True, blank=True, on_delete=models.PROTECT,
                                       related_name="reversed_by")
    posted_at = models.DateTimeField(null=True, blank=True, editable=False)
    posted_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                  related_name="+", editable=False)

    class Meta:
        verbose_name = _("journal entry")
        verbose_name_plural = _("journal entries")
        ordering = ["-date", "-number"]
        constraints = [models.UniqueConstraint(fields=["ledger", "number"], condition=~Q(number=""),
                                               name="entry_uniq_number")]
        indexes = [models.Index(fields=["ledger", "date"], name="entry_ledger_date"),
                   models.Index(fields=["source", "source_ref"], name="entry_source")]

    def __str__(self) -> str:
        return self.number or f"({self.label})"


class JournalLine(models.Model):
    entry = models.ForeignKey(JournalEntry, on_delete=models.CASCADE, related_name="lines")
    account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name="lines")
    label = models.CharField(_("label"), max_length=200, blank=True)
    debit = models.DecimalField(_("debit"), **MONEY)
    credit = models.DecimalField(_("credit"), **MONEY)
    amount_currency = models.DecimalField(_("amount in document currency"), **MONEY,
                                          help_text=_("Signed: positive for a debit."))
    partner_ref = models.CharField(_("partner reference"), max_length=64, blank=True)
    partner_name = models.CharField(_("partner"), max_length=200, blank=True)
    due_date = models.DateField(_("due date"), null=True, blank=True)
    tax_code = models.CharField(_("tax"), max_length=40, blank=True)
    tax_base = models.DecimalField(_("taxable base"), max_digits=20, decimal_places=4, null=True, blank=True)
    matching = models.ForeignKey(Reconciliation, null=True, blank=True, on_delete=models.SET_NULL,
                                 related_name="lines")

    class Meta:
        verbose_name = _("entry line")
        ordering = ["entry", "id"]
        constraints = [
            models.CheckConstraint(condition=Q(debit__gte=0) & Q(credit__gte=0), name="line_amounts_positive"),
            models.CheckConstraint(condition=Q(debit=0) | Q(credit=0), name="line_one_side"),
        ]
        indexes = [models.Index(fields=["account", "partner_ref"], name="line_account_partner")]

    def __str__(self) -> str:
        return f"{self.account_id} {self.debit}/{self.credit}"

    @property
    def balance(self) -> Decimal:
        return self.debit - self.credit


class CurrencyRate(EntityScopedModel):
    """Exchange rate of a currency against the ledger currency on a date."""
    currency = models.CharField(_("currency"), max_length=3)
    date = models.DateField(_("date"))
    rate = models.DecimalField(_("rate"), max_digits=20, decimal_places=10)

    class Meta:
        verbose_name = _("exchange rate")
        ordering = ["currency", "-date"]
        constraints = [models.UniqueConstraint(fields=["entity", "currency", "date"], name="rate_uniq_day"),
                       models.CheckConstraint(condition=Q(rate__gt=0), name="rate_positive")]
