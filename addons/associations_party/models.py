from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference


class RepresentationLevel(VReference):
    """Configurable levels: national, regional, local, base committee, cell."""


class PartyRepresentation(VModel):
    class Status(models.TextChoices):
        ACTIVE = "active", _("Active")
        SUSPENDED = "suspended", _("Suspended")
        CLOSED = "closed", _("Closed")

    association = models.ForeignKey(
        "omni_associations.Association",
        on_delete=models.CASCADE,
        related_name="+",
        verbose_name=_("party"),
    )
    parent = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="children",
        verbose_name=_("parent representation"),
    )
    level = models.ForeignKey(RepresentationLevel, on_delete=models.PROTECT, related_name="+")
    code = models.CharField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=180)
    country = models.CharField(_("country"), max_length=2, blank=True)
    city = models.CharField(_("city"), max_length=120, blank=True)
    constituency = models.CharField(_("constituency"), max_length=150, blank=True)
    address = models.CharField(_("address"), max_length=255, blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.ACTIVE)

    class Meta:
        ordering = ["association", "level", "name"]
        constraints = [
            models.UniqueConstraint(fields=["association", "code"], name="party_representation_code_once"),
        ]

    def __str__(self) -> str:
        return self.name


class PartyMandate(VModel):
    representation = models.ForeignKey(
        PartyRepresentation,
        on_delete=models.CASCADE,
        related_name="mandates",
        verbose_name=_("representation"),
    )
    member = models.ForeignKey(
        "omni_associations.Member",
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("member"),
    )
    role = models.CharField(_("role"), max_length=120)
    start = models.DateField(_("from"))
    end = models.DateField(_("until"), null=True, blank=True)

    class Meta:
        ordering = ["representation", "-start"]
