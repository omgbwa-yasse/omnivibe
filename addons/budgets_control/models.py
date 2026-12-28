"""Management control add-on of Budgets (24): variance thresholds and their alerts, profitability by
product, customer and analytic section (project)."""

from __future__ import annotations

from decimal import Decimal

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, unique_code


class AlertLevel(VReference):
    """Threshold of overrun against the expected spending to date (prorata of the period)."""

    threshold = models.DecimalField(_("overrun beyond (%)"), max_digits=6, decimal_places=2, default=Decimal("10"))
    tone = models.CharField(
        _("display"),
        max_length=8,
        default="warn",
        choices=[("info", _("Information")), ("warn", _("Warning")), ("danger", _("Critical"))],
    )
    notify = models.BooleanField(_("notify the budget holders"), default=True)

    class Meta(VReference.Meta):
        ordering = ["threshold"]
        constraints = [unique_code("budgets_control_level")]


class VarianceAlert(VModel):
    """An overrun detected by the nightly control (once per line, level and month)."""

    class Status(models.TextChoices):
        OPEN = "open", _("To explain")
        EXPLAINED = "explained", _("Explained")

    FINAL = ("explained",)
    line_id_ref = models.CharField(_("budget line"), max_length=40)
    line_label = models.CharField(_("line"), max_length=220)
    level = models.ForeignKey(AlertLevel, on_delete=models.PROTECT, related_name="+")
    month = models.DateField(_("month"))
    expected = models.DecimalField(_("expected to date"), max_digits=20, decimal_places=2)
    actual = models.DecimalField(_("actual"), max_digits=20, decimal_places=2)
    gap_percent = models.DecimalField(_("gap %"), max_digits=8, decimal_places=1)
    explanation = models.TextField(_("explanation / corrective action"), blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OPEN, editable=False)

    class Meta:
        ordering = ["-month", "-gap_percent"]
        constraints = [
            models.UniqueConstraint(
                fields=["entity", "line_id_ref", "level", "month"], name="budgets_control_alert_once"
            )
        ]
