"""Third-party warehousing / WMS (module 92, v0.2). Client goods are NOT the operator's inventory: they are kept
in their own ledger, by client, item, location, lot and handling unit (SSCC), inside the warehouses of module 19.
Sub-domains: references (zones, location types, discrepancy reasons), agreements and tariffs, client items (GTIN),
inbound (ASN, receipt, discrepancies, guided put-away), stock (units, holds, movements), outbound (waves, orders,
pick tasks, parcels with SSCC), cycle counts, value-added services and monthly statements. docs/06-classes.md."""

from __future__ import annotations

from decimal import Decimal

from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, money, unique_code

QTY = dict(max_digits=14, decimal_places=3)
ZONE_KINDS = [
    ("ambient", _("Ambient")),
    ("cold", _("Cold (2–8 °C)")),
    ("frozen", _("Frozen")),
    ("hazardous", _("Hazardous goods")),
    ("bulk", _("Bulk / floor")),
    ("quarantine", _("Quarantine")),
]

# ── SD01 References ───────────────────────────────────────────────────────────────────────────


class Zone(VReference):
    """Zone of a warehouse with its storage condition; an item that needs a condition only goes to a matching
    zone (RG01)."""

    warehouse = models.ForeignKey("omni_stock.Warehouse", on_delete=models.PROTECT, related_name="+")
    kind = models.CharField(_("storage condition"), max_length=10, choices=ZONE_KINDS, default="ambient")
    area_m2 = models.DecimalField(_("area m²"), max_digits=10, decimal_places=2, default=0)

    class Meta(VReference.Meta):
        constraints = [unique_code("wms_zone")]


class LocationType(VReference):
    """Kind of location: pallet rack, shelf, floor, dock; default capacity and maximum weight."""

    capacity_pallets = models.PositiveSmallIntegerField(_("capacity (pallets)"), default=1)
    max_weight_kg = models.DecimalField(_("max weight kg"), max_digits=10, decimal_places=2, default=0)
    is_dock = models.BooleanField(_("receiving / shipping dock"), default=False)
    is_pick_face = models.BooleanField(_("picking face"), default=False)

    class Meta(VReference.Meta):
        constraints = [unique_code("wms_locationtype")]


class DiscrepancyReason(VReference):
    """Reason of a receipt discrepancy or a count adjustment (short, damaged, expired…)."""

    class Meta(VReference.Meta):
        constraints = [unique_code("wms_discrepancyreason")]


class Location(VModel):
    warehouse = models.ForeignKey("omni_stock.Warehouse", on_delete=models.PROTECT, related_name="+")
    zone = models.ForeignKey(Zone, null=True, blank=True, on_delete=models.PROTECT, related_name="locations")
    type = models.ForeignKey(
        LocationType, null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name=_("location type")
    )
    code = models.CharField(_("code (aisle-rack-level-bin)"), max_length=30)
    aisle = models.CharField(_("aisle"), max_length=10, blank=True)
    rack = models.CharField(_("rack"), max_length=10, blank=True)
    level = models.CharField(_("level"), max_length=10, blank=True)
    kind = models.CharField(
        _("kind"),
        max_length=8,
        default="pallet",
        choices=[("pallet", _("Pallet rack")), ("shelf", _("Shelf")), ("floor", _("Floor")), ("dock", _("Dock"))],
    )
    capacity_pallets = models.PositiveSmallIntegerField(_("capacity (pallets)"), default=1)
    max_weight_kg = models.DecimalField(_("max weight kg"), max_digits=10, decimal_places=2, default=0)
    blocked = models.BooleanField(_("blocked"), default=False)
    last_counted_on = models.DateField(_("last counted on"), null=True, blank=True, editable=False)

    class Meta:
        ordering = ["code"]
        constraints = [models.UniqueConstraint(fields=["warehouse", "code"], name="wms_location_code")]

    def __str__(self) -> str:
        return self.code


# ── SD02 Agreements and tariffs ───────────────────────────────────────────────────────────────


class StorageAgreement(VModel):
    """Tariff agreed with a client (storage per pallet-day, handling in and out per unit, other lines)."""

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        ACTIVE = "active", _("Active")
        ENDED = "ended", _("Ended")

    FINAL = ("ended",)
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    reference = models.CharField(_("contract reference"), max_length=60, blank=True)
    start_date = models.DateField(_("start date"), null=True, blank=True)
    end_date = models.DateField(_("end date"), null=True, blank=True)
    pallet_day_rate = money("storage per pallet per day")
    handling_in_rate = money("handling in per unit")
    handling_out_rate = money("handling out per unit")
    minimum_monthly = money("minimum monthly billing")
    liability_limit = money("liability limit per kg")
    billed_until = models.DateField(_("billed until"), null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.DRAFT, editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    def __str__(self) -> str:
        return self.reference or f"{self.customer} #{self.pk}"


class TariffLine(VModel):
    """Other priced services of an agreement: per order, per picked line, per m² and month, value-added service."""

    class Kind(models.TextChoices):
        ORDER = "order", _("Per shipped order")
        PICK_LINE = "pick_line", _("Per picked line")
        M2_MONTH = "m2_month", _("Dedicated area per m² and month")
        SERVICE = "service", _("Value-added service (per unit)")

    agreement = models.ForeignKey(StorageAgreement, on_delete=models.CASCADE, related_name="tariff_lines")
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.SERVICE)
    label = models.CharField(_("label"), max_length=120)
    rate = money("rate")
    quantity = models.DecimalField(_("quantity (m² for an area)"), **QTY, default=Decimal("0"))

    def __str__(self) -> str:
        return self.label


# ── SD03 Client items ─────────────────────────────────────────────────────────────────────────


class Item(VModel):
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    sku = models.CharField(_("client SKU"), max_length=60)
    description = models.CharField(_("description"), max_length=255)
    barcode = models.CharField(_("barcode (GTIN)"), max_length=20, blank=True)
    units_per_pallet = models.PositiveIntegerField(_("units per pallet"), default=1)
    units_per_carton = models.PositiveIntegerField(_("units per carton"), default=1)
    unit_weight_kg = models.DecimalField(_("unit weight kg"), max_digits=10, decimal_places=3, default=0)
    storage_condition = models.CharField(_("storage condition"), max_length=10, choices=ZONE_KINDS, default="ambient")
    tracks_expiry = models.BooleanField(_("expiry tracked (FEFO)"), default=False)
    min_shelf_life_days = models.PositiveIntegerField(_("minimum remaining shelf life at receipt (days)"), default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["customer", "sku"], name="wms_item_sku")]

    def __str__(self) -> str:
        return self.sku


# ── SD04 Inbound ──────────────────────────────────────────────────────────────────────────────


class Receipt(VModel):
    """Advance shipping notice (ASN) then receipt at the dock."""

    class Status(models.TextChoices):
        EXPECTED = "expected", _("Expected (advance notice)")
        ARRIVED = "arrived", _("Arrived at the dock")
        RECEIVED = "received", _("Received and put away")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("received", "cancelled")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    asn_reference = models.CharField(_("client ASN reference"), max_length=60, blank=True)
    expected_on = models.DateField(_("expected on"))
    arrived_at = models.DateTimeField(_("arrived at"), null=True, blank=True, editable=False)
    received_on = models.DateField(_("received on"), null=True, blank=True, editable=False)
    dock = models.ForeignKey(Location, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    carrier_reference = models.CharField(_("carrier reference"), max_length=60, blank=True)
    truck_plate = models.CharField(_("truck"), max_length=20, blank=True)
    seal = models.CharField(_("seal"), max_length=30, blank=True)
    status = models.CharField(
        _("status"), max_length=10, choices=Status.choices, default=Status.EXPECTED, editable=False
    )
    status_reason = models.TextField(blank=True, editable=False)


class ReceiptLine(VModel):
    receipt = models.ForeignKey(Receipt, on_delete=models.CASCADE, related_name="lines")
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="+")
    expected_quantity = models.DecimalField(_("expected"), **QTY)
    received_quantity = models.DecimalField(_("received"), **QTY, default=Decimal("0"))
    damaged_quantity = models.DecimalField(_("damaged"), **QTY, default=Decimal("0"))
    lot = models.CharField(_("lot"), max_length=60, blank=True)
    expiry_date = models.DateField(_("expiry"), null=True, blank=True)
    sscc = models.CharField(_("SSCC"), max_length=18, blank=True)
    location = models.ForeignKey(Location, null=True, blank=True, on_delete=models.PROTECT, related_name="+")


class Discrepancy(VModel):
    """Difference found at receipt (short, over, damaged, short shelf life), reported to the client (RG09)."""

    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        NOTIFIED = "notified", _("Notified to the client")
        CLOSED = "closed", _("Closed")

    FINAL = ("closed",)
    receipt = models.ForeignKey(Receipt, on_delete=models.CASCADE, related_name="discrepancies")
    line = models.ForeignKey(ReceiptLine, null=True, blank=True, on_delete=models.CASCADE, related_name="+")
    kind = models.CharField(
        _("kind"),
        max_length=10,
        choices=[
            ("short", _("Short")),
            ("over", _("Over")),
            ("damaged", _("Damaged")),
            ("shelf_life", _("Short shelf life")),
        ],
    )
    quantity = models.DecimalField(_("quantity"), **QTY)
    reason = models.ForeignKey(DiscrepancyReason, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    note = models.CharField(_("note"), max_length=255, blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OPEN, editable=False)
    status_reason = models.TextField(blank=True, editable=False)


# ── SD05 Stock ────────────────────────────────────────────────────────────────────────────────


class StockUnit(VModel):
    """Quantity of a client item at a location (lot, handling unit), available or on hold."""

    class Status(models.TextChoices):
        AVAILABLE = "available", _("Available")
        QUARANTINE = "quarantine", _("Quarantine")
        BLOCKED = "blocked", _("Blocked by the client")

    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="units")
    location = models.ForeignKey(Location, on_delete=models.PROTECT, related_name="units")
    lot = models.CharField(_("lot"), max_length=60, blank=True)
    expiry_date = models.DateField(_("expiry"), null=True, blank=True)
    sscc = models.CharField(_("SSCC"), max_length=18, blank=True)
    received_on = models.DateField(_("received on"))
    quantity = models.DecimalField(_("quantity"), **QTY)
    reserved = models.DecimalField(_("reserved"), **QTY, default=Decimal("0"), editable=False)
    hold = models.CharField(_("hold"), max_length=10, choices=Status.choices, default=Status.AVAILABLE, editable=False)
    hold_reason = models.CharField(_("hold reason"), max_length=255, blank=True, editable=False)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(quantity__gte=0), name="wms_unit_non_negative"),
            models.CheckConstraint(condition=Q(reserved__lte=models.F("quantity")), name="wms_unit_reserved_le_qty"),
        ]


class PutawayTask(VModel):
    """Guided put-away of a received unit from the dock to a suggested location (RG10)."""

    class Status(models.TextChoices):
        OPEN = "open", _("To put away")
        DONE = "done", _("Done")

    FINAL = ("done",)
    unit = models.ForeignKey(StockUnit, on_delete=models.CASCADE, related_name="+")
    receipt = models.ForeignKey(Receipt, null=True, blank=True, on_delete=models.CASCADE, related_name="putaways")
    suggested = models.ForeignKey(
        Location,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("suggested location"),
    )
    location = models.ForeignKey(
        Location,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("location used"),
        editable=False,
    )
    done_at = models.DateTimeField(_("done at"), null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=6, choices=Status.choices, default=Status.OPEN, editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class Movement(VModel):
    """Every quantity change of client stock (traceability, storage billing)."""

    kind = models.CharField(
        _("kind"),
        max_length=6,
        choices=[("in", _("In")), ("move", _("Move")), ("out", _("Out")), ("adjust", _("Count adjustment"))],
    )
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="+")
    quantity = models.DecimalField(_("quantity"), **QTY)
    date = models.DateField(_("date"))
    from_location = models.ForeignKey(Location, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    to_location = models.ForeignKey(Location, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    lot = models.CharField(_("lot"), max_length=60, blank=True)
    reference = models.CharField(_("reference"), max_length=60, blank=True)

    class Meta:
        ordering = ["date", "id"]
        indexes = [models.Index(fields=["entity", "customer", "date"])]


# ── SD06 Outbound ─────────────────────────────────────────────────────────────────────────────


class Wave(VModel):
    """Group of orders released together for picking (RG11)."""

    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        RELEASED = "released", _("Released")
        CLOSED = "closed", _("Closed")

    FINAL = ("closed",)
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    planned_on = models.DateField(_("planned on"))
    carrier = models.CharField(_("carrier / route"), max_length=120, blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OPEN, editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    def __str__(self) -> str:
        return self.number or f"#{self.pk}"


class Order(VModel):
    """Outbound order: allocate (FIFO / FEFO), pick, pack, ship."""

    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        ALLOCATED = "allocated", _("Allocated")
        PICKED = "picked", _("Picked")
        SHIPPED = "shipped", _("Shipped")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("shipped", "cancelled")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    client_reference = models.CharField(_("client order reference"), max_length=60, blank=True)
    wave = models.ForeignKey(Wave, null=True, blank=True, on_delete=models.SET_NULL, related_name="orders")
    consignee = models.CharField(_("consignee"), max_length=200)
    address = models.CharField(_("delivery address"), max_length=255, blank=True)
    requested_on = models.DateField(_("requested on"), null=True, blank=True)
    priority = models.PositiveSmallIntegerField(_("priority"), default=5)
    min_shelf_life_days = models.PositiveIntegerField(_("minimum remaining shelf life at shipping (days)"), default=0)
    carrier = models.CharField(_("carrier"), max_length=120, blank=True)
    tracking_number = models.CharField(_("tracking number"), max_length=60, blank=True)
    shipped_on = models.DateField(_("shipped on"), null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OPEN, editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class OrderLine(VModel):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="lines")
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="+")
    quantity = models.DecimalField(_("quantity"), **QTY)
    lot = models.CharField(_("requested lot"), max_length=60, blank=True)
    picked_quantity = models.DecimalField(_("picked"), **QTY, default=Decimal("0"), editable=False)


class PickTask(VModel):
    """Quantity to take from one stock unit for an order line (allocation, then picking)."""

    class Status(models.TextChoices):
        OPEN = "open", _("To pick")
        PICKED = "picked", _("Picked")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("picked", "cancelled")
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="tasks")
    line = models.ForeignKey(OrderLine, on_delete=models.CASCADE, related_name="tasks")
    unit = models.ForeignKey(StockUnit, on_delete=models.PROTECT, related_name="tasks")
    location = models.ForeignKey(Location, on_delete=models.PROTECT, related_name="+")
    quantity = models.DecimalField(_("quantity"), **QTY)
    picked_quantity = models.DecimalField(_("picked"), **QTY, default=Decimal("0"), editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OPEN, editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        ordering = ["location__code", "id"]


class Parcel(VModel):
    """Shipping unit (carton or pallet) of an order, labelled with an SSCC (RG15)."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="parcels")
    kind = models.CharField(
        _("kind"), max_length=8, default="carton", choices=[("carton", _("Carton")), ("pallet", _("Pallet"))]
    )
    sscc = models.CharField(_("SSCC"), max_length=18, blank=True, editable=False)
    weight_kg = models.DecimalField(_("weight kg"), max_digits=10, decimal_places=2, default=0)
    contents = models.CharField(_("contents"), max_length=255, blank=True)


# ── SD07 Cycle counts ─────────────────────────────────────────────────────────────────────────


class CycleCount(VModel):
    """Count of a set of locations; validation books the differences as adjustments (RG12)."""

    class Status(models.TextChoices):
        PLANNED = "planned", _("Planned")
        COUNTING = "counting", _("Counting")
        VALIDATED = "validated", _("Validated")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("validated", "cancelled")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    zone = models.ForeignKey(Zone, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    planned_on = models.DateField(_("planned on"))
    blind = models.BooleanField(_("blind count (expected quantity hidden)"), default=True)
    status = models.CharField(
        _("status"), max_length=10, choices=Status.choices, default=Status.PLANNED, editable=False
    )
    status_reason = models.TextField(blank=True, editable=False)

    def __str__(self) -> str:
        return self.number or f"#{self.pk}"


class CountLine(VModel):
    count = models.ForeignKey(CycleCount, on_delete=models.CASCADE, related_name="lines")
    unit = models.ForeignKey(StockUnit, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    location = models.ForeignKey(Location, on_delete=models.PROTECT, related_name="+")
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="+")
    lot = models.CharField(_("lot"), max_length=60, blank=True)
    expected_quantity = models.DecimalField(_("expected"), **QTY, default=Decimal("0"), editable=False)
    counted_quantity = models.DecimalField(_("counted"), **QTY, null=True, blank=True)
    reason = models.ForeignKey(DiscrepancyReason, null=True, blank=True, on_delete=models.PROTECT, related_name="+")


# ── SD08 Value-added services and statements ──────────────────────────────────────────────────


class ValueAddedService(VModel):
    """Labelling, kitting, repacking… done for the client, priced by a tariff line of the agreement."""

    agreement = models.ForeignKey(StorageAgreement, on_delete=models.PROTECT, related_name="services")
    tariff = models.ForeignKey(TariffLine, on_delete=models.PROTECT, related_name="+")
    date = models.DateField(_("date"))
    quantity = models.DecimalField(_("quantity"), **QTY)
    order = models.ForeignKey(Order, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    receipt = models.ForeignKey(Receipt, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    note = models.CharField(_("note"), max_length=255, blank=True)


class BillingStatement(VModel):
    """Statement of a billed period of an agreement, with its invoice (module 17)."""

    agreement = models.ForeignKey(StorageAgreement, on_delete=models.PROTECT, related_name="statements")
    start = models.DateField(_("from"))
    end = models.DateField(_("to"))
    pallet_days = models.PositiveIntegerField(_("pallet-days"), default=0)
    units_in = models.DecimalField(_("units in"), **QTY, default=Decimal("0"))
    units_out = models.DecimalField(_("units out"), **QTY, default=Decimal("0"))
    orders = models.PositiveIntegerField(_("orders shipped"), default=0)
    pick_lines = models.PositiveIntegerField(_("lines picked"), default=0)
    storage_amount = money("storage")
    handling_amount = money("handling")
    services_amount = money("other services")
    minimum_adjustment = money("minimum adjustment")
    total = money("total")
    invoice = models.ForeignKey(
        "omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )

    class Meta:
        ordering = ["-end"]
