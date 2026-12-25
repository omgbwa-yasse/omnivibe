"""Real estate agency (module 61): mandates, listings, leads, visits, offers, deals and commissions."""
from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, currency, money

KIND = [("sale", _("Sale")), ("rental", _("Rental"))]
PROPERTY = [("apartment", _("Apartment")), ("house", _("House")), ("land", _("Land")), ("shop", _("Shop")),
            ("office", _("Office")), ("building", _("Building")), ("other", _("Other"))]


class Mandate(VModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        ACTIVE = "active", _("Active")
        UNDER_OFFER = "under_offer", _("Under offer")
        COMPLETED = "completed", _("Completed")
        EXPIRED = "expired", _("Expired")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("completed", "expired", "cancelled")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    owner = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+",
                              verbose_name=_("principal (owner)"))
    kind = models.CharField(_("kind"), max_length=6, choices=KIND, default="sale")
    exclusive = models.BooleanField(_("exclusive"), default=False)
    start_date = models.DateField(_("start"))
    end_date = models.DateField(_("end"))
    asking_price = money("asking price")
    currency = currency()
    commission_rate = models.DecimalField(_("commission %"), max_digits=5, decimal_places=2, default=Decimal("5"))
    commission_fixed = money("fixed commission")
    commission_payer = models.CharField(_("commission paid by"), max_length=6, default="owner",
                                        choices=[("owner", _("Owner")), ("buyer", _("Buyer"))])
    contract = models.ForeignKey("omni_contracts.Contract", null=True, blank=True, on_delete=models.PROTECT,
                                 related_name="+", verbose_name=_("signed contract (module 76)"))
    agent = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                              related_name="+", verbose_name=_("agent"))
    status = models.CharField(_("status"), max_length=12, choices=Status.choices, default=Status.DRAFT,
                              editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)
    activated_at = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        ordering = ["-start_date"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "number"], condition=~Q(number=""), name="uniq_rea_mandate"),
            models.CheckConstraint(condition=Q(end_date__gt=models.F("start_date")), name="rea_mandate_dates"),
        ]

    def __str__(self) -> str:
        return self.number or f"#{self.pk}"


class Listing(VModel):
    """The property offered under a mandate (one listing per mandate)."""
    mandate = models.OneToOneField(Mandate, on_delete=models.PROTECT, related_name="listing")
    title = models.CharField(_("title"), max_length=200)
    property_type = models.CharField(_("property type"), max_length=10, choices=PROPERTY, default="apartment")
    address = models.CharField(_("address"), max_length=255, blank=True)
    city = models.CharField(_("city"), max_length=120)
    district = models.CharField(_("district"), max_length=120, blank=True)
    surface = models.DecimalField(_("surface m²"), max_digits=10, decimal_places=2, null=True, blank=True)
    land_surface = models.DecimalField(_("land m²"), max_digits=12, decimal_places=2, null=True, blank=True)
    rooms = models.PositiveSmallIntegerField(_("rooms"), null=True, blank=True)
    price = money("advertised price")
    title_deed = models.CharField(_("title deed reference"), max_length=80, blank=True)
    description = models.TextField(_("description"), blank=True)
    published = models.BooleanField(_("published"), default=False)

    def __str__(self) -> str:
        return self.title


class Lead(VModel):
    """A prospect's search (buyer or tenant)."""
    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        WON = "won", _("Won")
        LOST = "lost", _("Lost")

    FINAL = ("won", "lost")
    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    kind = models.CharField(_("kind"), max_length=6, choices=KIND, default="sale")
    property_type = models.CharField(_("property type"), max_length=10, choices=PROPERTY, blank=True)
    city = models.CharField(_("city"), max_length=120, blank=True)
    budget_max = money("maximum budget")
    rooms_min = models.PositiveSmallIntegerField(_("minimum rooms"), default=0)
    notes = models.TextField(_("notes"), blank=True)
    status = models.CharField(_("status"), max_length=6, choices=Status.choices, default=Status.OPEN,
                              editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)


class Visit(VModel):
    class Status(models.TextChoices):
        PLANNED = "planned", _("Planned")
        DONE = "done", _("Done")
        NO_SHOW = "no_show", _("No show")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("done", "no_show", "cancelled")
    listing = models.ForeignKey(Listing, on_delete=models.PROTECT, related_name="visits")
    visitor = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    agent = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                              related_name="+")
    scheduled_at = models.DateTimeField(_("scheduled at"))
    interest = models.PositiveSmallIntegerField(_("interest (0–5)"), default=0)
    feedback = models.TextField(_("feedback"), blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PLANNED,
                              editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)


class Offer(VModel):
    class Status(models.TextChoices):
        SUBMITTED = "submitted", _("Submitted")
        ACCEPTED = "accepted", _("Accepted")
        REFUSED = "refused", _("Refused")
        WITHDRAWN = "withdrawn", _("Withdrawn")

    FINAL = ("accepted", "refused", "withdrawn")
    listing = models.ForeignKey(Listing, on_delete=models.PROTECT, related_name="offers")
    buyer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    amount = money("amount")
    conditions = models.TextField(_("conditions (financing…)"), blank=True)
    valid_until = models.DateField(_("valid until"), null=True, blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.SUBMITTED,
                              editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(amount__gt=0), name="rea_offer_positive")]


class Deal(VModel):
    """Concluded sale or letting; its closing bills the commission (module 17)."""
    class Status(models.TextChoices):
        SIGNED = "signed", _("Preliminary agreement signed")
        CLOSED = "closed", _("Closed (deed signed)")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("closed", "cancelled")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    offer = models.OneToOneField(Offer, on_delete=models.PROTECT, related_name="deal")
    price = money("price", editable=False)
    commission = money("commission", editable=False)
    notary = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT,
                               related_name="+", verbose_name=_("notary"))
    deed_date = models.DateField(_("deed date"), null=True, blank=True)
    invoice = models.ForeignKey("omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.SIGNED,
                              editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)


class AgentCommission(VModel):
    """Share of a deal's commission paid to an agent."""
    deal = models.ForeignKey(Deal, on_delete=models.PROTECT, related_name="agent_shares")
    agent = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    rate = models.DecimalField(_("share %"), max_digits=5, decimal_places=2)
    amount = money("amount")
    paid = models.BooleanField(_("paid"), default=False)
