"""Journal entry analytics add-on of Internal audit (122): configurable tests run on the posted entries
of a period (duplicates, split payments, out-of-period, week-end, round amounts, Benford's law, large
amounts, unusual accounts); each anomaly is reviewed and may become a finding of an audit."""

from __future__ import annotations

from decimal import Decimal

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, unique_code


class AnalyticTest(VReference):
    class Kind(models.TextChoices):
        DUPLICATES = "duplicates", _("Possible duplicates (same amount, account and partner)")
        SPLIT = "split", _("Split payments under an approval threshold")
        OUT_OF_PERIOD = "out_of_period", _("Entries posted long after their date")
        WEEKEND = "weekend", _("Entries dated on a week-end or a holiday")
        ROUND = "round", _("Large round amounts")
        BENFORD = "benford", _("First digits far from Benford's law")
        LARGE = "large", _("Amounts above a threshold")
        RARE_ACCOUNT = "rare_account", _("Accounts rarely used")
        MANUAL_CASH = "manual_cash", _("Manual entries on cash or bank accounts")

    kind = models.CharField(_("test"), max_length=16, choices=Kind.choices)
    threshold = models.DecimalField(_("amount threshold"), max_digits=20, decimal_places=2, default=Decimal("0"))
    days = models.PositiveIntegerField(_("window (days)"), default=7)
    count = models.PositiveIntegerField(_("count"), default=2, help_text=_("Number of payments, or uses of an account"))
    severity = models.CharField(
        _("severity"),
        max_length=8,
        default="medium",
        choices=[("low", _("Low")), ("medium", _("Medium")), ("high", _("High"))],
    )

    class Meta(VReference.Meta):
        constraints = [unique_code("ia_analytic_test")]


class AnalyticRun(VModel):
    """One run of the tests on the posted entries of a period."""

    start = models.DateField(_("from"))
    end = models.DateField(_("until"))
    entries = models.PositiveIntegerField(_("entries analysed"), default=0, editable=False)
    anomalies = models.PositiveIntegerField(_("anomalies"), default=0, editable=False)
    ran_at = models.DateTimeField(_("run at"), null=True, blank=True, editable=False)
    summary = models.JSONField(_("result per test"), default=dict, blank=True, editable=False)

    class Meta:
        ordering = ["-id"]

    def __str__(self) -> str:
        return f"{self.start:%d/%m/%Y} – {self.end:%d/%m/%Y}"


class Anomaly(VModel):
    class Status(models.TextChoices):
        OPEN = "open", _("To review")
        JUSTIFIED = "justified", _("Justified")
        ESCALATED = "escalated", _("Finding raised")

    FINAL = ("justified", "escalated")
    run = models.ForeignKey(AnalyticRun, on_delete=models.CASCADE, related_name="items")
    test = models.ForeignKey(AnalyticTest, on_delete=models.PROTECT, related_name="+")
    entry_number = models.CharField(_("entry"), max_length=200, blank=True)
    date = models.DateField(_("date"), null=True, blank=True)
    account = models.CharField(_("account"), max_length=20, blank=True)
    partner = models.CharField(_("partner"), max_length=200, blank=True)
    amount = models.DecimalField(_("amount"), max_digits=20, decimal_places=2, default=Decimal("0"))
    description = models.TextField(_("why it is flagged"))
    justification = models.TextField(_("justification"), blank=True)
    finding_ref = models.CharField(_("finding"), max_length=40, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OPEN, editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)

    class Meta:
        ordering = ["run_id", "-amount"]
