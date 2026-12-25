"""Module 29 — budgets: versions (initial, amending), lines by account and section, commitments, credit
transfers. Actuals are read from the posted entries of module 25 (and from module 119 when a line has a section).
"""
from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.core.models import OmniModel

USER = settings.AUTH_USER_MODEL
MONEY: dict[str, Any] = {"max_digits": 20, "decimal_places": 4}


class Budget(OmniModel):
    class Kind(models.TextChoices):
        INITIAL = "initial", _("Initial budget")
        AMENDING = "amending", _("Amending budget")

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        SUBMITTED = "submitted", _("Submitted")
        VOTED = "voted", _("Voted, in force")
        SUPERSEDED = "superseded", _("Replaced by an amending budget")
        REJECTED = "rejected", _("Rejected")
        CLOSED = "closed", _("Closed")

    name = models.CharField(_("name"), max_length=150)
    year = models.PositiveSmallIntegerField(_("year"))
    start = models.DateField(_("from"))
    end = models.DateField(_("until"))
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.INITIAL)
    amends = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="amendments",
                               verbose_name=_("amended budget"))
    status = models.CharField(_("status"), max_length=12, choices=Status.choices, default=Status.DRAFT)
    currency = models.CharField(_("currency"), max_length=3)
    submitted_at = models.DateTimeField(null=True, blank=True, editable=False)
    submitted_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    voted_on = models.DateField(_("voted on"), null=True, blank=True)
    voted_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    vote_reference = models.CharField(_("deliberation reference"), max_length=80, blank=True)
    decision_note = models.TextField(_("decision note"), blank=True)

    class Meta:
        verbose_name = _("budget")
        ordering = ["-year", "-created_at"]
        constraints = [models.CheckConstraint(condition=Q(end__gte=models.F("start")), name="budget_dates")]

    def __str__(self) -> str:
        return self.name


class BudgetLine(OmniModel):
    class Kind(models.TextChoices):
        EXPENSE = "expense", _("Expense")
        INCOME = "income", _("Income")

    budget = models.ForeignKey(Budget, on_delete=models.CASCADE, related_name="lines")
    code = models.CharField(_("line code"), max_length=30)
    label = models.CharField(_("label"), max_length=200)
    kind = models.CharField(_("kind"), max_length=8, choices=Kind.choices, default=Kind.EXPENSE)
    account_prefix = models.CharField(_("accounts starting with"), max_length=20)
    section_code = models.CharField(_("analytic section"), max_length=30, blank=True)
    amount = models.DecimalField(_("credit voted"), **MONEY)
    note = models.CharField(_("justification"), max_length=300, blank=True)

    class Meta:
        verbose_name = _("budget line")
        ordering = ["budget", "code"]
        constraints = [models.UniqueConstraint(fields=["budget", "code"], name="budgetline_uniq_code"),
                       models.CheckConstraint(condition=Q(amount__gte=0), name="budgetline_amount_positive")]

    def __str__(self) -> str:
        return f"{self.code} {self.label}"


class Commitment(OmniModel):
    """F05 — reservation of credit before the expense (purchase order, contract…)."""
    class State(models.TextChoices):
        OPEN = "open", _("Open")
        CONSUMED = "consumed", _("Settled")
        RELEASED = "released", _("Released")

    line = models.ForeignKey(BudgetLine, on_delete=models.PROTECT, related_name="commitments")
    date = models.DateField(_("date"))
    amount = models.DecimalField(_("amount"), **MONEY)
    label = models.CharField(_("label"), max_length=200)
    reference = models.CharField(_("reference"), max_length=80, blank=True)
    supplier = models.CharField(_("supplier"), max_length=200, blank=True)
    source = models.CharField(_("source module"), max_length=40, blank=True)
    source_ref = models.CharField(_("source reference"), max_length=80, blank=True)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.OPEN)
    over_budget = models.BooleanField(_("over the available credit"), default=False)
    closed_reason = models.CharField(_("reason"), max_length=300, blank=True)

    class Meta:
        verbose_name = _("commitment")
        ordering = ["-date", "-created_at"]
        constraints = [models.CheckConstraint(condition=Q(amount__gt=0), name="commitment_amount_positive")]

    def __str__(self) -> str:
        return self.label


class CreditTransfer(OmniModel):
    """F06 — move credit between two lines of the budget in force."""
    class State(models.TextChoices):
        PENDING = "pending", _("To approve")
        DONE = "done", _("Done")
        REJECTED = "rejected", _("Rejected")

    budget = models.ForeignKey(Budget, on_delete=models.CASCADE, related_name="transfers")
    source = models.ForeignKey(BudgetLine, on_delete=models.PROTECT, related_name="transfers_out")
    target = models.ForeignKey(BudgetLine, on_delete=models.PROTECT, related_name="transfers_in")
    amount = models.DecimalField(_("amount"), **MONEY)
    reason = models.CharField(_("reason"), max_length=300)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.PENDING)
    decided_by = models.ForeignKey(USER, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    decided_at = models.DateTimeField(null=True, blank=True)
    decision_note = models.CharField(_("decision note"), max_length=300, blank=True)

    class Meta:
        verbose_name = _("credit transfer")
        ordering = ["-created_at"]
        constraints = [models.CheckConstraint(condition=Q(amount__gt=0), name="credit_transfer_positive")]

    def __str__(self) -> str:
        return f"{self.source_id} → {self.target_id} {self.amount}"


ZERO = Decimal(0)
