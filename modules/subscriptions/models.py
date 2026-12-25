"""Module 75 Abonnements: plans, subscriptions billed periodically through Sales, renewals, cancellations."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money


class Plan(SectorModel):
    code = models.SlugField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=120)
    price = money(_("price per period"))
    period_months = models.PositiveIntegerField(_("period (months)"), default=1)
    trial_days = models.PositiveIntegerField(_("trial days"), default=0)
    access_tags = models.JSONField(_("access rights"), default=list, blank=True,
                                   help_text='e.g. ["gym", "pool"]: read by gym / park access control')

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="subscriptions_plan_uniq")]


class Subscription(SectorModel):
    class State(models.TextChoices):
        TRIAL = "trial", _("Trial")
        ACTIVE = "active", _("Active")
        SUSPENDED = "suspended", _("Suspended (unpaid)")
        CANCELLED = "cancelled", _("Cancelled")

    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name="subscriptions")
    start_date = models.DateField(_("start"))
    current_period_end = models.DateField(_("current period end"))
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.ACTIVE)
    auto_renew = models.BooleanField(_("automatic renewal"), default=True)
    cancelled_on = models.DateField(_("cancelled on"), null=True, blank=True)
    cancel_reason = models.CharField(_("reason"), max_length=255, blank=True)
    last_invoice = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT,
                                     related_name="+")
