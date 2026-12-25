"""Reference lists (docs/03-configuration.md § 3.2). Never deleted once used: archived instead."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import OmniReferenceModel


class Criticality(models.TextChoices):
    A = "A", _("A — critical")
    B = "B", _("B — important")
    C = "C", _("C — minor")


class EquipmentType(OmniReferenceModel):
    """T1 — the type drives the code prefix, default criticality, meter and technical fields."""
    prefix = models.CharField(_("code prefix"), max_length=10)
    default_criticality = models.CharField(_("default criticality"), max_length=1, choices=Criticality.choices,
                                           default=Criticality.B)
    meter_unit = models.CharField(_("default meter unit"), max_length=20, blank=True,
                                  help_text=_("e.g. h, km, cycles; empty = no meter created"))
    # [{"code": "power_kw", "label": "Puissance (kW)", "type": "decimal|integer|text|date", "required": false}]
    spec_fields = models.JSONField(_("technical fields"), default=list, blank=True)

    class Meta(OmniReferenceModel.Meta):
        verbose_name = _("equipment type")
        verbose_name_plural = _("equipment types")

    def in_use(self) -> bool:
        return self.equipment.exists()


class FailureMode(OmniReferenceModel):
    """ISO 14224 failure mode."""

    class Meta(OmniReferenceModel.Meta):
        verbose_name = _("failure mode")

    def in_use(self) -> bool:
        return self.work_orders.exists()


class FailureCause(OmniReferenceModel):
    """ISO 14224 failure cause."""

    class Meta(OmniReferenceModel.Meta):
        verbose_name = _("failure cause")

    def in_use(self) -> bool:
        return self.work_orders.exists()


class Remedy(OmniReferenceModel):
    """ISO 14224 maintenance activity (remedy)."""

    class Meta(OmniReferenceModel.Meta):
        verbose_name = _("remedy")

    def in_use(self) -> bool:
        return self.work_orders.exists()
