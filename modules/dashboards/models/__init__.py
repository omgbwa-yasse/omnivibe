"""Models of module 37 (docs/06-classes.md). Indicators are not stored: they live in omni.indicators."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.core.models import Entity, OmniModel, Unit

VALUE = {"max_digits": 20, "decimal_places": 4}


class Shape(models.TextChoices):
    KPI = "kpi", _("Figure")
    TREND = "trend", _("Figure with trend")
    BAR = "bar", _("Bars")
    LINE = "line", _("Line")
    TABLE = "table", _("Table")


class Period(models.TextChoices):
    TODAY = "today", _("Today")
    D7 = "7d", _("Last 7 days")
    D30 = "30d", _("Last 30 days")
    MONTH = "month", _("This month")
    QUARTER = "quarter", _("This quarter")
    YEAR = "year", _("This year")


class Dashboard(OmniModel):
    class Visibility(models.TextChoices):
        PRIVATE = "private", _("Private")
        UNIT = "unit", _("Unit")
        ENTITY = "entity", _("Entity")

    name = models.CharField(_("name"), max_length=120)
    code = models.CharField(_("code"), max_length=50, blank=True, help_text=_("Delivered dashboards (F10)"))
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    visibility = models.CharField(max_length=10, choices=Visibility.choices, default=Visibility.PRIVATE)
    unit = models.ForeignKey(Unit, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    is_entity_default = models.BooleanField(default=False)
    archived_at = models.DateTimeField(null=True, blank=True)
    report_frequency = models.CharField(_("PDF by email"), max_length=8, blank=True,
                                        choices=[("weekly", _("Every Monday")),
                                                 ("monthly", _("On the 1st of the month"))])
    report_recipients = models.TextField(_("recipients"), blank=True, help_text=_("Emails separated by commas"))
    report_last_sent = models.DateField(null=True, blank=True, editable=False)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "code"], condition=~Q(code=""), name="dash_code_unique"),
            models.UniqueConstraint(fields=["entity"], condition=Q(is_entity_default=True),
                                    name="dash_one_entity_default"),
            models.CheckConstraint(condition=~Q(visibility="unit") | Q(unit__isnull=False), name="dash_unit_shared"),
        ]

    def __str__(self):
        return self.name

    @property
    def is_shared(self) -> bool:
        return self.visibility != self.Visibility.PRIVATE


class Widget(OmniModel):
    dashboard = models.ForeignKey(Dashboard, on_delete=models.CASCADE, related_name="widgets")
    indicator = models.CharField(_("indicator"), max_length=100)
    title = models.CharField(_("title"), max_length=120, blank=True)
    shape = models.CharField(max_length=10, choices=Shape.choices, default=Shape.KPI)
    period = models.CharField(max_length=10, choices=Period.choices, default=Period.D30)
    width = models.PositiveSmallIntegerField(default=1)
    order = models.PositiveIntegerField(default=0)
    target = models.DecimalField(null=True, blank=True, **VALUE)
    warn_at = models.DecimalField(null=True, blank=True, **VALUE)
    alert_at = models.DecimalField(null=True, blank=True, **VALUE)

    class Meta:
        ordering = ["order", "created_at"]
        constraints = [models.CheckConstraint(condition=Q(width__gte=1, width__lte=4), name="widget_width_1_4")]


class DashboardPreference(models.Model):
    """F06 — the dashboard a user opens by default in an entity."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    dashboard = models.ForeignKey(Dashboard, on_delete=models.CASCADE, related_name="+")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "entity"], name="dash_pref_unique")]

    def __str__(self):
        return f"{self.user_id} → {self.dashboard_id}"


class Snapshot(models.Model):
    """F07 — value of an indicator on a day, for trends and lines."""
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    indicator = models.CharField(max_length=100)
    day = models.DateField()
    value = models.DecimalField(null=True, **VALUE)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "indicator", "day"], name="snapshot_unique")]
        indexes = [models.Index(fields=["entity", "indicator", "day"])]

    def __str__(self):
        return f"{self.indicator} {self.day}: {self.value}"


class IndicatorAlert(OmniModel):
    class Operator(models.TextChoices):
        GT = "gt", ">"
        GTE = "gte", "≥"
        LT = "lt", "<"
        LTE = "lte", "≤"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    indicator = models.CharField(max_length=100)
    period = models.CharField(max_length=10, choices=Period.choices, default=Period.TODAY)
    operator = models.CharField(max_length=3, choices=Operator.choices)
    threshold = models.DecimalField(**VALUE)
    recipients = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name="+")
    is_active = models.BooleanField(default=True)
    triggered = models.BooleanField(default=False)
    last_value = models.DecimalField(null=True, blank=True, **VALUE)
    last_checked_at = models.DateTimeField(null=True, blank=True)
    last_triggered_at = models.DateTimeField(null=True, blank=True)

    def holds(self, value) -> bool:
        if value is None:
            return False
        return {"gt": value > self.threshold, "gte": value >= self.threshold,
                "lt": value < self.threshold, "lte": value <= self.threshold}[self.operator]
