"""Service contracts: covered sites, included hours, response time; coverage of each intervention."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money


class Contract(SectorModel):
    class State(models.TextChoices):
        ACTIVE = "active", _("Active")
        ENDED = "ended", _("Ended")

    number = models.CharField(_("number"), max_length=30, blank=True, editable=False)
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+",
                                 verbose_name=_("customer"))
    sites = models.ManyToManyField("omni_field_service.ServiceSite", blank=True, related_name="+",
                                   verbose_name=_("covered sites (none = all the customer's sites)"))
    starts_on = models.DateField(_("starts on"))
    ends_on = models.DateField(_("ends on"))
    included_hours = models.DecimalField(_("hours included"), max_digits=8, decimal_places=2, default=0)
    used_hours = models.DecimalField(_("hours used"), max_digits=8, decimal_places=2, default=0, editable=False)
    response_hours = models.PositiveSmallIntegerField(_("response time (hours)"), default=24)
    price = money(_("price of the contract"))
    state = models.CharField(_("state"), max_length=8, choices=State.choices, default=State.ACTIVE)

    class Meta:
        ordering = ["-starts_on"]


class Coverage(SectorModel):
    intervention = models.OneToOneField("omni_field_service.Intervention", on_delete=models.CASCADE,
                                        related_name="+", verbose_name=_("intervention"))
    contract = models.ForeignKey(Contract, null=True, blank=True, on_delete=models.SET_NULL, related_name="coverages")
    covered = models.BooleanField(_("covered by the contract"), default=False)
    reason = models.CharField(_("why"), max_length=200, blank=True)
    hours = models.DecimalField(_("hours counted"), max_digits=8, decimal_places=2, default=0)
    invoiced_although_covered = models.BooleanField(_("invoiced although covered"), default=False)

    class Meta:
        ordering = ["-id"]
