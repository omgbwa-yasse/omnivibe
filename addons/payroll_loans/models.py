"""Loans and salary advances to employees, repaid by deductions on the payslip."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money


class Loan(SectorModel):
    class Kind(models.TextChoices):
        LOAN = "loan", _("Loan")
        ADVANCE = "advance", _("Salary advance")

    class State(models.TextChoices):
        DRAFT = "draft", _("Requested")
        ACTIVE = "active", _("Being repaid")
        REPAID = "repaid", _("Repaid")
        CANCELLED = "cancelled", _("Cancelled")

    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    employee = models.ForeignKey("omni_hr.Employee", on_delete=models.PROTECT, related_name="+")
    kind = models.CharField(_("kind"), max_length=8, choices=Kind.choices, default=Kind.LOAN)
    principal = money(_("amount lent"))
    installment = money(_("monthly installment"))
    first_month = models.DateField(_("first deduction (month)"))
    reason = models.CharField(_("purpose"), max_length=200, blank=True)
    repaid = money(_("repaid"), default=0)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.DRAFT)
    LOCKED = ("repaid",)

    class Meta:
        ordering = ["-id"]

    @property
    def balance(self):
        return self.principal - self.repaid

    def __str__(self) -> str:
        return f"{self.number or self.pk} — {self.employee}"


class Installment(SectorModel):
    class State(models.TextChoices):
        PLANNED = "planned", _("On the payslip in preparation")
        DEDUCTED = "deducted", _("Deducted (period closed)")

    loan = models.ForeignKey(Loan, on_delete=models.PROTECT, related_name="installments")
    period = models.ForeignKey("omni_payroll.PayPeriod", on_delete=models.PROTECT, related_name="+")
    amount = money(_("amount"))
    variable = models.ForeignKey("omni_payroll.VariableElement", null=True, blank=True, on_delete=models.SET_NULL,
                                 related_name="+", editable=False)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.PLANNED)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["loan", "period"], name="payroll_loans_one_per_period")]
