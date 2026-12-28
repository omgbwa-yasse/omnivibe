from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class CustomIndicator(SectorModel):
    """An indicator built without code on the data of any installed module (count, sum, average…)."""

    class Aggregate(models.TextChoices):
        COUNT = "count", _("Number of records")
        SUM = "sum", _("Sum")
        AVG = "avg", _("Average")
        MIN = "min", _("Minimum")
        MAX = "max", _("Maximum")

    class Unit(models.TextChoices):
        COUNT = "count", _("Number")
        CURRENCY = "currency", _("Amount")
        PERCENT = "percent", _("Percentage")
        HOURS = "hours", _("Hours")
        DAYS = "days", _("Days")

    class Direction(models.TextChoices):
        UP = "up", _("More is better")
        DOWN = "down", _("Less is better")

    name = models.CharField(_("name"), max_length=120)
    source = models.CharField(_("data"), max_length=120, help_text="Modèle de données, ex. omni_sales.SalesDocument")
    aggregate = models.CharField(_("calculation"), max_length=8, choices=Aggregate.choices, default=Aggregate.COUNT)
    field = models.CharField(_("field"), max_length=80, blank=True, help_text="Champ numérique (sauf pour le nombre)")
    date_field = models.CharField(_("date field"), max_length=80, blank=True,
                                  help_text="Champ daté qui situe l'enregistrement dans la période ; vide = stock")
    filters = models.JSONField(_("filters"), default=dict, blank=True, help_text='{"status": "paid"}')
    unit = models.CharField(_("unit"), max_length=10, choices=Unit.choices, default=Unit.COUNT)
    direction = models.CharField(_("direction"), max_length=4, choices=Direction.choices, default=Direction.UP)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("custom indicator")

    @property
    def code(self) -> str:
        return f"dashboards_studio.{self.pk}"


class Placement(models.Model):
    """Where a widget of module 37 sits on the free grid (12 columns)."""

    widget = models.OneToOneField("omni_dashboards.Widget", on_delete=models.CASCADE, related_name="placement")
    x = models.PositiveSmallIntegerField(default=0)
    y = models.PositiveSmallIntegerField(default=0)
    w = models.PositiveSmallIntegerField(default=3)
    h = models.PositiveSmallIntegerField(default=2)
