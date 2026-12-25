"""Module 76 Contrats: typed contracts (T1) with parties, term, renewal, amendments and alerts."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money


class ContractType(SectorModel):
    code = models.SlugField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=120)
    default_months = models.PositiveIntegerField(_("default term (months)"), default=12)
    auto_renew = models.BooleanField(_("tacit renewal"), default=False)
    notice_days = models.PositiveIntegerField(_("notice (days)"), default=30)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="contracts_type_uniq")]


class Contract(SectorModel):
    class State(models.TextChoices):
        DRAFT = "draft", _("Draft")
        ACTIVE = "active", _("In force")
        EXPIRED = "expired", _("Expired")
        TERMINATED = "terminated", _("Terminated")

    number = models.CharField(_("number"), max_length=40, blank=True)
    type = models.ForeignKey(ContractType, on_delete=models.PROTECT, related_name="contracts")
    party = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    title = models.CharField(_("title"), max_length=200)
    start_date = models.DateField(_("start"))
    end_date = models.DateField(_("end"), null=True, blank=True)
    amount = money(_("amount"))
    periodicity = models.CharField(_("billing periodicity"), max_length=10, default="once",
                                   choices=[("once", _("Once")), ("monthly", _("Monthly")),
                                            ("yearly", _("Yearly"))])
    state = models.CharField(_("state"), max_length=12, choices=State.choices, default=State.DRAFT)
    signed_on = models.DateField(_("signed on"), null=True, blank=True)
    terminated_on = models.DateField(_("terminated on"), null=True, blank=True)
    termination_reason = models.CharField(_("termination reason"), max_length=255, blank=True)
    consumed = money(_("amount consumed"), editable=False)


class Amendment(SectorModel):
    contract = models.ForeignKey(Contract, on_delete=models.CASCADE, related_name="amendments")
    date = models.DateField(_("date"))
    description = models.TextField(_("description"))
    new_end_date = models.DateField(_("new end"), null=True, blank=True)
    new_amount = money(_("new amount"), null=True, blank=True)
