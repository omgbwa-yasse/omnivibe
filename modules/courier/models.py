"""On-demand courier (module 93, v0.2): zones and zone fares, service levels, merchants (accounts and payouts),
couriers (documents, cash limit, pay), orders with several stops, routes, live tracking and history, proof of
delivery, cash on delivery and remittances, incidents and returns, ratings. docs/06-classes.md."""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, money, unique_code

COORD = dict(max_digits=9, decimal_places=6, null=True, blank=True)
VEHICLES = [
    ("foot", _("On foot")),
    ("bike", _("Bicycle")),
    ("moto", _("Motorbike")),
    ("car", _("Car")),
    ("van", _("Van")),
]

# ── SD01 References: zones, fares, service levels, incident types ────────────────────────────


class Zone(VReference):
    """Delivery zone (district), a centre and a radius; orders are priced zone to zone when a fare exists."""

    lat = models.DecimalField(_("centre latitude"), **COORD)
    lng = models.DecimalField(_("centre longitude"), **COORD)
    radius_km = models.DecimalField(_("radius km"), max_digits=6, decimal_places=2, default=2)

    class Meta(VReference.Meta):
        constraints = [unique_code("courier_zone")]


class ZoneFare(VModel):
    """Flat price between two zones (both directions), instead of the distance price (RG01)."""

    from_zone = models.ForeignKey(Zone, on_delete=models.CASCADE, related_name="+")
    to_zone = models.ForeignKey(Zone, on_delete=models.CASCADE, related_name="+")
    price = money("price")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["from_zone", "to_zone"], name="courier_zonefare_once")]

    def __str__(self) -> str:
        return f"{self.from_zone} → {self.to_zone}"


class ServiceLevel(VReference):
    """Standard, express, scheduled…: price multiplier and promised delivery time (RG01, RG13)."""

    multiplier = models.DecimalField(_("price multiplier"), max_digits=4, decimal_places=2, default=1)
    max_minutes = models.PositiveIntegerField(_("promised delivery time (minutes)"), default=120)

    class Meta(VReference.Meta):
        constraints = [unique_code("courier_servicelevel")]


class IncidentType(VReference):
    """Kind of incident: recipient absent, wrong address, refused, damaged, accident…"""

    fails_delivery = models.BooleanField(_("the delivery fails"), default=True)
    returns_to_sender = models.BooleanField(_("goods return to the sender"), default=True)

    class Meta(VReference.Meta):
        constraints = [unique_code("courier_incidenttype")]


# ── SD02 Merchants ────────────────────────────────────────────────────────────────────────────


class Merchant(VModel):
    """Shop or company that sends parcels regularly: billing mode and cash-on-delivery payout terms."""

    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    billing = models.CharField(
        _("billing"),
        max_length=10,
        default="from_cod",
        choices=[
            ("from_cod", _("Deducted from cash collected")),
            ("monthly", _("Monthly invoice")),
            ("prepaid", _("Prepaid")),
        ],
    )
    cod_fee_rate = models.DecimalField(_("cash-on-delivery fee %"), max_digits=5, decimal_places=2, default=0)
    payout_phone = models.CharField(_("payout mobile money number"), max_length=40, blank=True)
    is_active = models.BooleanField(_("active"), default=True)

    def __str__(self) -> str:
        return str(self.contact)


class MerchantPayout(VModel):
    """Cash collected for a merchant, minus delivery prices and fees, paid back (RG12)."""

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        PAID = "paid", _("Paid")

    FINAL = ("paid",)
    merchant = models.ForeignKey(Merchant, on_delete=models.PROTECT, related_name="payouts")
    start = models.DateField(_("from"))
    end = models.DateField(_("to"))
    order_count = models.PositiveIntegerField(_("orders"), default=0, editable=False)
    cod_collected = money("cash collected", editable=False)
    delivery_fees = money("delivery prices deducted", editable=False)
    cod_fees = money("cash-on-delivery fees", editable=False)
    net = money("net to pay", editable=False)
    reference = models.CharField(_("payment reference"), max_length=60, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=6, choices=Status.choices, default=Status.DRAFT, editable=False)
    status_reason = models.TextField(blank=True, editable=False)


# ── SD03 Couriers ─────────────────────────────────────────────────────────────────────────────


class Courier(VModel):
    class Status(models.TextChoices):
        OFF = "off", _("Off duty")
        AVAILABLE = "available", _("Available")

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("app account"),
    )
    name = models.CharField(_("name"), max_length=150)
    phone = models.CharField(_("phone"), max_length=40)
    vehicle = models.CharField(_("vehicle"), max_length=8, default="moto", choices=VEHICLES)
    plate = models.CharField(_("plate"), max_length=20, blank=True)
    home_zone = models.ForeignKey(Zone, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    employment = models.CharField(
        _("employment"),
        max_length=10,
        default="freelance",
        choices=[("employee", _("Employee")), ("freelance", _("Freelance"))],
    )
    commission_rate = models.DecimalField(_("commission % of the price"), max_digits=5, decimal_places=2, default=0)
    cash_limit = money("cash limit held")
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OFF, editable=False)
    status_reason = models.TextField(blank=True, editable=False)
    lat = models.DecimalField(**COORD, editable=False)
    lng = models.DecimalField(**COORD, editable=False)
    seen_at = models.DateTimeField(null=True, blank=True, editable=False)

    def __str__(self) -> str:
        return self.name


class CourierDocument(VModel):
    """Licence, insurance, identity: a courier with an expired document cannot start a shift (RG14)."""

    courier = models.ForeignKey(Courier, on_delete=models.CASCADE, related_name="documents")
    kind = models.CharField(
        _("kind"),
        max_length=12,
        choices=[
            ("licence", _("Driving licence")),
            ("insurance", _("Insurance")),
            ("identity", _("Identity document")),
            ("registration", _("Registration")),
        ],
    )
    number = models.CharField(_("number"), max_length=60, blank=True)
    expires_on = models.DateField(_("expires on"), null=True, blank=True)


class CourierPayout(VModel):
    """Pay of a courier for a period: per delivery + commission (RG11)."""

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        PAID = "paid", _("Paid")

    FINAL = ("paid",)
    courier = models.ForeignKey(Courier, on_delete=models.PROTECT, related_name="payouts")
    start = models.DateField(_("from"))
    end = models.DateField(_("to"))
    deliveries = models.PositiveIntegerField(_("deliveries"), default=0, editable=False)
    amount = money("amount", editable=False)
    reference = models.CharField(_("payment reference"), max_length=60, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=6, choices=Status.choices, default=Status.DRAFT, editable=False)
    status_reason = models.TextField(blank=True, editable=False)


# ── SD04 Routes and orders ────────────────────────────────────────────────────────────────────


class Route(VModel):
    """Planned round of a courier for the day: orders in sequence (RG15)."""

    class Status(models.TextChoices):
        PLANNED = "planned", _("Planned")
        STARTED = "started", _("Started")
        CLOSED = "closed", _("Closed")

    FINAL = ("closed",)
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    courier = models.ForeignKey(Courier, on_delete=models.PROTECT, related_name="routes")
    date = models.DateField(_("date"))
    zone = models.ForeignKey(Zone, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    distance_km = models.DecimalField(
        _("planned distance km"), max_digits=8, decimal_places=2, default=0, editable=False
    )
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.PLANNED, editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    def __str__(self) -> str:
        return self.number or f"#{self.pk}"


class CourierOrder(VModel):
    class Status(models.TextChoices):
        CREATED = "created", _("Created")
        ASSIGNED = "assigned", _("Assigned")
        PICKED_UP = "picked_up", _("Picked up")
        DELIVERED = "delivered", _("Delivered")
        FAILED = "failed", _("Failed, returned")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("delivered", "failed", "cancelled")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    merchant = models.ForeignKey(Merchant, null=True, blank=True, on_delete=models.PROTECT, related_name="orders")
    service_level = models.ForeignKey(
        ServiceLevel, null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name=_("service level")
    )
    route = models.ForeignKey(Route, null=True, blank=True, on_delete=models.SET_NULL, related_name="orders")
    sequence = models.PositiveSmallIntegerField(_("order in the route"), default=0, editable=False)
    pickup_address = models.CharField(_("pickup address"), max_length=255)
    pickup_lat = models.DecimalField(**COORD)
    pickup_lng = models.DecimalField(**COORD)
    pickup_zone = models.ForeignKey(
        Zone, null=True, blank=True, on_delete=models.SET_NULL, related_name="+", editable=False
    )
    dropoff_address = models.CharField(_("delivery address"), max_length=255)
    dropoff_lat = models.DecimalField(**COORD)
    dropoff_lng = models.DecimalField(**COORD)
    dropoff_zone = models.ForeignKey(
        Zone, null=True, blank=True, on_delete=models.SET_NULL, related_name="+", editable=False
    )
    recipient_name = models.CharField(_("recipient"), max_length=150)
    recipient_phone = models.CharField(_("recipient phone"), max_length=40)
    description = models.CharField(_("parcel"), max_length=255, blank=True)
    weight_kg = models.DecimalField(_("weight kg"), max_digits=8, decimal_places=2, default=0)
    scheduled_for = models.DateTimeField(_("scheduled for"), null=True, blank=True)
    distance_km = models.DecimalField(_("distance km"), max_digits=8, decimal_places=2, default=0, editable=False)
    price = money("price", editable=False)
    cod_amount = money("cash to collect on delivery")
    courier = models.ForeignKey(
        Courier, null=True, blank=True, on_delete=models.PROTECT, related_name="orders", editable=False
    )
    delivery_code = models.CharField(max_length=6, editable=False)
    assigned_at = models.DateTimeField(null=True, blank=True, editable=False)
    picked_at = models.DateTimeField(null=True, blank=True, editable=False)
    delivered_at = models.DateTimeField(null=True, blank=True, editable=False)
    delivered_to = models.CharField(_("handed to"), max_length=150, blank=True, editable=False)
    proof_photo = models.CharField(_("photo proof (file)"), max_length=255, blank=True, editable=False)
    late = models.BooleanField(_("late against the promise"), default=False, editable=False)
    payment_number = models.CharField(_("payment (module 28)"), max_length=40, blank=True, editable=False)
    cod_remitted = models.BooleanField(_("cash remitted by the courier"), default=False, editable=False)
    remittance = models.ForeignKey(
        "CashRemittance", null=True, blank=True, on_delete=models.SET_NULL, related_name="orders", editable=False
    )
    courier_payout = models.ForeignKey(
        CourierPayout, null=True, blank=True, on_delete=models.SET_NULL, related_name="orders", editable=False
    )
    merchant_payout = models.ForeignKey(
        MerchantPayout, null=True, blank=True, on_delete=models.SET_NULL, related_name="orders", editable=False
    )
    status = models.CharField(
        _("status"), max_length=10, choices=Status.choices, default=Status.CREATED, editable=False
    )
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["entity", "status"])]

    def __str__(self) -> str:
        return self.number or f"#{self.pk}"


class Stop(VModel):
    """Extra pickup or drop-off of an order with several stops (RG08)."""

    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        DONE = "done", _("Done")
        SKIPPED = "skipped", _("Skipped")

    order = models.ForeignKey(CourierOrder, on_delete=models.CASCADE, related_name="stops")
    sequence = models.PositiveSmallIntegerField(_("sequence"), default=1)
    kind = models.CharField(
        _("kind"), max_length=8, default="dropoff", choices=[("pickup", _("Pickup")), ("dropoff", _("Drop-off"))]
    )
    address = models.CharField(_("address"), max_length=255)
    lat = models.DecimalField(**COORD)
    lng = models.DecimalField(**COORD)
    contact_name = models.CharField(_("contact"), max_length=150, blank=True)
    contact_phone = models.CharField(_("phone"), max_length=40, blank=True)
    cod_amount = money("cash to collect")
    done_at = models.DateTimeField(_("done at"), null=True, blank=True, editable=False)
    state = models.CharField(_("state"), max_length=8, choices=Status.choices, default=Status.PENDING, editable=False)

    class Meta:
        ordering = ["order", "sequence"]


class OrderEvent(VModel):
    """Timestamped history of an order (each status, scan, note) with the position (RG17)."""

    order = models.ForeignKey(CourierOrder, on_delete=models.CASCADE, related_name="events")
    code = models.CharField(_("event"), max_length=30)
    at = models.DateTimeField(_("at"))
    lat = models.DecimalField(**COORD)
    lng = models.DecimalField(**COORD)
    note = models.CharField(_("note"), max_length=255, blank=True)

    class Meta:
        ordering = ["order", "at"]


class TrackPoint(VModel):
    courier = models.ForeignKey(Courier, on_delete=models.CASCADE, related_name="track")
    order = models.ForeignKey(CourierOrder, null=True, blank=True, on_delete=models.CASCADE, related_name="track")
    lat = models.DecimalField(max_digits=9, decimal_places=6)
    lng = models.DecimalField(max_digits=9, decimal_places=6)
    at = models.DateTimeField(_("at"))

    class Meta:
        ordering = ["-at"]


# ── SD05 Incidents, cash, ratings ─────────────────────────────────────────────────────────────


class Incident(VModel):
    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        RESOLVED = "resolved", _("Resolved")

    FINAL = ("resolved",)
    order = models.ForeignKey(CourierOrder, on_delete=models.CASCADE, related_name="incidents")
    type = models.ForeignKey(IncidentType, on_delete=models.PROTECT, related_name="+")
    at = models.DateTimeField(_("at"))
    note = models.TextField(_("note"), blank=True)
    resolution = models.TextField(_("resolution"), blank=True, editable=False)
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.OPEN, editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class CashRemittance(VModel):
    """Cash handed over by a courier: expected (collected, not remitted) vs received (RG10)."""

    class Status(models.TextChoices):
        OPEN = "open", _("To check")
        VALIDATED = "validated", _("Validated")
        DISPUTED = "disputed", _("Disputed")

    FINAL = ("validated",)
    courier = models.ForeignKey(Courier, on_delete=models.PROTECT, related_name="remittances")
    date = models.DateField(_("date"))
    expected = money("expected", editable=False)
    received = money("received")
    difference = money("difference", editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OPEN, editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class Rating(VModel):
    """Rating of a delivered order by the customer (1 to 5) (RG16)."""

    order = models.OneToOneField(CourierOrder, on_delete=models.CASCADE, related_name="rating")
    score = models.PositiveSmallIntegerField(_("score (1–5)"))
    comment = models.CharField(_("comment"), max_length=255, blank=True)
