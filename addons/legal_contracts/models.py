"""Link between legal matters (module legal) and contracts (module contracts)."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Link(SectorModel):
    class Role(models.TextChoices):
        DISPUTED = "disputed", _("Contract in dispute")
        BASIS = "basis", _("Contract at the origin of the matter")
        ADVICE = "advice", _("Contract under review (advice)")

    matter = models.ForeignKey("omni_legal.Matter", on_delete=models.CASCADE, related_name="+",
                               verbose_name=_("matter"))
    contract = models.ForeignKey("omni_contracts.Contract", on_delete=models.PROTECT, related_name="+",
                                 verbose_name=_("contract"))
    role = models.CharField(_("role"), max_length=10, choices=Role.choices, default=Role.DISPUTED)
    note = models.CharField(_("note"), max_length=300, blank=True)

    class Meta:
        ordering = ["-id"]
        constraints = [models.UniqueConstraint(fields=["matter", "contract"], name="legal_contract_link_uniq")]
