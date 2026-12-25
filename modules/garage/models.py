"""Garage (module 49) v0.2: workshop references, vehicles, bookings, check-in, repair orders with versioned
quotes, jobs and clocked time, parts and sublet work, quality control, warranties, service reminders,
manufacturer recalls and courtesy vehicles (docs/06-classes.md)."""

from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, money

FUEL = [
    ("petrol", _("Petrol")),
    ("diesel", _("Diesel")),
    ("hybrid", _("Hybrid")),
    ("electric", _("Electric")),
    ("lpg", _("LPG")),
]
HOURS = {"max_digits": 8, "decimal_places": 2}


def _user(verbose: str, **kw) -> models.ForeignKey:
    return models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_(verbose),
        **kw,
    )


# ── SD01 Workshop references ──────────────────────────────────────────────────────────────────


class Bay(VReference):
    """Workshop bay: lift, pit, bench, paint booth (T1)."""

    class Kind(models.TextChoices):
        LIFT = "lift", _("Lift")
        PIT = "pit", _("Pit")
        BENCH = "bench", _("Bench")
        BOOTH = "booth", _("Paint booth")
        WASH = "wash", _("Wash bay")

    kind = models.CharField(_("kind"), max_length=8, choices=Kind.choices, default=Kind.LIFT)

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="garage_bay_code")]


class LabourRate(VReference):
    """Hourly rate by trade: mechanics, electrics, bodywork, painting."""

    hourly_rate = money("hourly rate")

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="garage_rate_code")]


class Operation(VReference):
    """Flat-rate catalogue (barème): standard time, trade, warranty, parts usually needed."""

    rate = models.ForeignKey(
        LabourRate, on_delete=models.PROTECT, related_name="operations", verbose_name=_("trade rate")
    )
    standard_hours = models.DecimalField(_("standard time (h)"), default=Decimal("1"), **HOURS)
    warranty_days = models.PositiveIntegerField(_("warranty (days)"), default=0)
    parts = models.JSONField(
        _("usual parts"), default=list, blank=True, help_text=_("List of {product_code, quantity}")
    )

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="garage_operation_code")]


class ServicePlan(VReference):
    """Maintenance schedule: every N km or M months (manufacturer or house plan)."""

    interval_km = models.PositiveIntegerField(_("every (km)"), default=10000)
    interval_months = models.PositiveIntegerField(_("every (months)"), default=12)

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="garage_plan_code")]


class ServicePlanItem(VModel):
    plan = models.ForeignKey(ServicePlan, on_delete=models.CASCADE, related_name="items", verbose_name=_("plan"))
    operation = models.ForeignKey(Operation, on_delete=models.PROTECT, related_name="+", verbose_name=_("operation"))
    every_n_services = models.PositiveSmallIntegerField(_("every N services"), default=1)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["plan", "operation"], name="garage_plan_item")]


class InspectionPoint(VReference):
    """Point of the check-in walk-around or of the quality control."""

    class Stage(models.TextChoices):
        CHECKIN = "checkin", _("Check-in")
        QC = "qc", _("Quality control")

    stage = models.CharField(_("stage"), max_length=8, choices=Stage.choices)

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="garage_point_code")]


# ── SD02 Vehicles ─────────────────────────────────────────────────────────────────────────────


class Vehicle(VModel):
    customer = models.ForeignKey(
        "omni_contacts.Contact", on_delete=models.PROTECT, related_name="+", verbose_name=_("owner")
    )
    plate = models.CharField(_("registration plate"), max_length=20)
    vin = models.CharField(_("VIN (ISO 3779)"), max_length=17, blank=True)
    make = models.CharField(_("make"), max_length=60)
    model = models.CharField(_("model"), max_length=60, blank=True)
    year = models.PositiveSmallIntegerField(_("year"), null=True, blank=True)
    fuel = models.CharField(_("fuel"), max_length=10, blank=True, choices=FUEL)
    colour = models.CharField(_("colour"), max_length=30, blank=True)
    engine = models.CharField(_("engine"), max_length=40, blank=True)
    first_registration = models.DateField(_("first registration"), null=True, blank=True)
    service_plan = models.ForeignKey(
        ServicePlan,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="vehicles",
        verbose_name=_("service plan"),
    )
    mileage = models.PositiveIntegerField(_("mileage (km)"), default=0, editable=False)
    mileage_on = models.DateField(_("mileage read on"), null=True, blank=True, editable=False)
    next_service_km = models.PositiveIntegerField(_("next service at (km)"), null=True, blank=True)
    next_service_date = models.DateField(_("next service date"), null=True, blank=True)
    notes = models.TextField(_("notes"), blank=True)

    class Meta:
        ordering = ["plate"]
        constraints = [models.UniqueConstraint(fields=["entity", "plate"], name="garage_vehicle_plate")]

    def __str__(self) -> str:
        return f"{self.plate} {self.make} {self.model}".strip()


# ── SD03 Bookings and check-in ────────────────────────────────────────────────────────────────


class Booking(VModel):
    """Workshop appointment, turned into a repair order when the car arrives."""

    class Status(models.TextChoices):
        BOOKED = "booked", _("Booked")
        ARRIVED = "arrived", _("Arrived")
        NO_SHOW = "no_show", _("No-show")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("arrived", "no_show", "cancelled")
    vehicle = models.ForeignKey(Vehicle, on_delete=models.PROTECT, related_name="bookings", verbose_name=_("vehicle"))
    start = models.DateTimeField(_("appointment"))
    hours = models.DecimalField(_("planned hours"), default=Decimal("1"), **HOURS)
    bay = models.ForeignKey(
        Bay, null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name=_("bay")
    )
    request = models.TextField(_("request"))
    order = models.ForeignKey(
        "RepairOrder", null=True, blank=True, on_delete=models.SET_NULL, related_name="+", editable=False
    )
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.BOOKED, editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        ordering = ["start"]


class RepairOrder(VModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Received")
        QUOTED = "quoted", _("Quote sent")
        APPROVED = "approved", _("Approved by the customer")
        IN_PROGRESS = "in_progress", _("In the workshop")
        WAITING_PARTS = "waiting_parts", _("Waiting for parts")
        DONE = "done", _("Work done")
        DELIVERED = "delivered", _("Delivered and invoiced")
        CANCELLED = "cancelled", _("Cancelled")

    class Source(models.TextChoices):
        WALK_IN = "walk_in", _("Walk-in")
        BOOKING = "booking", _("Appointment")
        REMINDER = "reminder", _("Service reminder")
        RECALL = "recall", _("Manufacturer recall")
        WARRANTY = "warranty", _("Warranty claim")
        INTERNAL = "internal", _("Internal fleet")

    FINAL = ("delivered", "cancelled")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    vehicle = models.ForeignKey(Vehicle, on_delete=models.PROTECT, related_name="orders", verbose_name=_("vehicle"))
    date_in = models.DateField(_("received on"))
    mileage_in = models.PositiveIntegerField(_("mileage on arrival"))
    complaint = models.TextField(_("customer complaint"))
    diagnosis = models.TextField(_("diagnosis"), blank=True)
    promised_on = models.DateField(_("promised for"), null=True, blank=True)
    advisor = _user("service advisor")
    bay = models.ForeignKey(
        Bay, null=True, blank=True, on_delete=models.PROTECT, related_name="orders", verbose_name=_("bay")
    )
    source = models.CharField(_("source"), max_length=10, choices=Source.choices, default=Source.WALK_IN)
    source_ref = models.CharField(
        _("source reference"),
        max_length=80,
        blank=True,
        help_text=_("Caller module and record (e.g. vehicle_rental:12)"),
    )
    total = money("total excl. tax", editable=False)
    invoice = models.ForeignKey(
        "omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT, related_name="+", editable=False
    )
    approved_at = models.DateTimeField(null=True, blank=True, editable=False)
    delivered_at = models.DateTimeField(null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=14, choices=Status.choices, default=Status.DRAFT, editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        ordering = ["-date_in"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "number"], condition=~Q(number=""), name="garage_order_number")
        ]

    def __str__(self) -> str:
        return self.number or f"#{self.pk}"


class CheckIn(VModel):
    """Walk-around at reception: mileage, fuel, damages, belongings, signed by the customer (proof)."""

    order = models.OneToOneField(
        RepairOrder, on_delete=models.CASCADE, related_name="checkin", verbose_name=_("repair order")
    )
    at = models.DateTimeField(_("checked in at"))
    fuel_eighths = models.PositiveSmallIntegerField(_("fuel (eighths)"), default=4)
    damages = models.TextField(_("existing damages"), blank=True)
    belongings = models.CharField(_("belongings left in the vehicle"), max_length=255, blank=True)
    points = models.JSONField(_("points checked"), default=dict, blank=True, help_text=_("{point_code: ok | note}"))
    signed_by = models.CharField(_("signed by"), max_length=120, blank=True)
    signed_at = models.DateTimeField(_("signed at"), null=True, blank=True, editable=False)


# ── SD04 Quotes ───────────────────────────────────────────────────────────────────────────────


class Quote(VModel):
    """Versioned quote of a repair order: a new version supersedes the previous one (RG08)."""

    class Status(models.TextChoices):
        SENT = "sent", _("Sent")
        ACCEPTED = "accepted", _("Accepted")
        REFUSED = "refused", _("Refused")
        SUPERSEDED = "superseded", _("Superseded")
        EXPIRED = "expired", _("Expired")

    FINAL = ("accepted", "refused", "superseded", "expired")
    order = models.ForeignKey(
        RepairOrder, on_delete=models.CASCADE, related_name="quotes", verbose_name=_("repair order")
    )
    version = models.PositiveSmallIntegerField(_("version"), editable=False)
    total = money("total excl. tax", editable=False)
    lines = models.JSONField(_("quoted lines"), default=list, editable=False)
    valid_until = models.DateField(_("valid until"), editable=False)
    accepted_by = models.CharField(_("accepted by"), max_length=120, blank=True, editable=False)
    decided_at = models.DateTimeField(_("decided at"), null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.SENT, editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        ordering = ["order", "-version"]
        constraints = [models.UniqueConstraint(fields=["order", "version"], name="garage_quote_version")]

    def __str__(self) -> str:
        return f"{self.order} v{self.version}"


# ── SD05 Work: jobs, time, lines ──────────────────────────────────────────────────────────────


class Job(VModel):
    """One operation of the order, assigned to a technician and a bay; billed at standard time."""

    class Status(models.TextChoices):
        TODO = "todo", _("To do")
        IN_PROGRESS = "in_progress", _("In progress")
        DONE = "done", _("Done")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("done", "cancelled")
    order = models.ForeignKey(
        RepairOrder, on_delete=models.CASCADE, related_name="jobs", verbose_name=_("repair order")
    )
    operation = models.ForeignKey(
        Operation, null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name=_("operation")
    )
    description = models.CharField(_("description"), max_length=255, blank=True)
    rate = models.ForeignKey(
        LabourRate, null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name=_("trade rate")
    )
    standard_hours = models.DecimalField(_("billed time (h)"), default=Decimal("1"), **HOURS)
    technician = _user("technician")
    bay = models.ForeignKey(
        Bay, null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name=_("bay")
    )
    worked_hours = models.DecimalField(_("clocked time (h)"), default=Decimal("0"), editable=False, **HOURS)
    status = models.CharField(_("status"), max_length=12, choices=Status.choices, default=Status.TODO, editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    def __str__(self) -> str:
        return self.description


class TimeEntry(VModel):
    """Technician clocking on a job (one running entry at a time per technician, RG10)."""

    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="times", verbose_name=_("job"))
    technician = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+", verbose_name=_("technician")
    )
    started_at = models.DateTimeField(_("started at"))
    ended_at = models.DateTimeField(_("ended at"), null=True, blank=True)
    hours = models.DecimalField(_("hours"), default=Decimal("0"), editable=False, **HOURS)

    class Meta:
        ordering = ["-started_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["technician"], condition=Q(ended_at__isnull=True), name="garage_one_running_clock"
            )
        ]


class RepairLine(VModel):
    class Kind(models.TextChoices):
        LABOUR = "labour", _("Labour")
        PART = "part", _("Part")
        SUBLET = "sublet", _("Sublet work")

    order = models.ForeignKey(
        RepairOrder, on_delete=models.CASCADE, related_name="lines", verbose_name=_("repair order")
    )
    kind = models.CharField(_("kind"), max_length=8, choices=Kind.choices)
    job = models.ForeignKey(
        Job, null=True, blank=True, on_delete=models.CASCADE, related_name="lines", verbose_name=_("job")
    )
    product = models.ForeignKey(
        "omni_products.Product",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("part"),
    )
    description = models.CharField(_("description"), max_length=255)
    quantity = models.DecimalField(_("quantity / hours"), max_digits=10, decimal_places=2, default=Decimal("1"))
    unit_price = money("unit price")
    technician = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    warranty_days = models.PositiveIntegerField(_("warranty (days)"), default=0)
    under_warranty = models.BooleanField(_("covered by a warranty"), default=False, editable=False)
    stock_move_id = models.PositiveBigIntegerField(null=True, blank=True, editable=False)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(kind="part", product__isnull=False) | ~Q(kind="part"), name="garage_part_has_product"
            )
        ]

    @property
    def amount(self) -> Decimal:
        if self.under_warranty:
            return Decimal("0.00")
        return (self.quantity * self.unit_price).quantize(Decimal("0.01"))


class PartRequest(VModel):
    """Part missing from stock: ordered from a supplier (module 18) then received and fitted (RG12)."""

    class Status(models.TextChoices):
        REQUESTED = "requested", _("Requested")
        ORDERED = "ordered", _("Ordered")
        RECEIVED = "received", _("Received")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("received", "cancelled")
    order = models.ForeignKey(
        RepairOrder, on_delete=models.CASCADE, related_name="part_requests", verbose_name=_("repair order")
    )
    product = models.ForeignKey(
        "omni_products.Product", on_delete=models.PROTECT, related_name="+", verbose_name=_("part")
    )
    quantity = models.DecimalField(_("quantity"), max_digits=10, decimal_places=2, default=Decimal("1"))
    supplier = models.ForeignKey(
        "omni_contacts.Contact",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("supplier"),
    )
    expected_on = models.DateField(_("expected on"), null=True, blank=True)
    purchase_order_id = models.PositiveBigIntegerField(null=True, blank=True, editable=False)
    status = models.CharField(
        _("status"), max_length=10, choices=Status.choices, default=Status.REQUESTED, editable=False
    )
    status_reason = models.TextField(blank=True, editable=False)


class Sublet(VModel):
    """Work sent to a third party (machining, glass, air conditioning…), re-invoiced with a margin (RG13)."""

    class Status(models.TextChoices):
        REQUESTED = "requested", _("Requested")
        SENT = "sent", _("Sent out")
        RETURNED = "returned", _("Returned")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("returned", "cancelled")
    order = models.ForeignKey(
        RepairOrder, on_delete=models.CASCADE, related_name="sublets", verbose_name=_("repair order")
    )
    supplier = models.ForeignKey(
        "omni_contacts.Contact", on_delete=models.PROTECT, related_name="+", verbose_name=_("subcontractor")
    )
    description = models.CharField(_("description"), max_length=255)
    cost = money("cost")
    price = money("price to the customer")
    line = models.ForeignKey(
        RepairLine, null=True, blank=True, on_delete=models.SET_NULL, related_name="+", editable=False
    )
    status = models.CharField(
        _("status"), max_length=10, choices=Status.choices, default=Status.REQUESTED, editable=False
    )
    status_reason = models.TextField(blank=True, editable=False)


class QualityCheck(VModel):
    """Control before delivery by someone other than the technicians of the order (RG14)."""

    class Result(models.TextChoices):
        PASSED = "passed", _("Passed")
        FAILED = "failed", _("Failed")

    order = models.ForeignKey(
        RepairOrder, on_delete=models.CASCADE, related_name="quality_checks", verbose_name=_("repair order")
    )
    checked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+", verbose_name=_("checked by")
    )
    at = models.DateTimeField(_("checked at"))
    road_test_km = models.PositiveIntegerField(_("road test (km)"), default=0)
    points = models.JSONField(_("points checked"), default=dict, blank=True)
    result = models.CharField(_("result"), max_length=8, choices=Result.choices)
    notes = models.TextField(_("notes"), blank=True)

    class Meta:
        ordering = ["-at"]


# ── SD06 After-sales: warranties, reminders, recalls ──────────────────────────────────────────


class Warranty(VModel):
    """Warranty given at delivery on a part or labour line, by date and optionally mileage (RG07, RG16)."""

    vehicle = models.ForeignKey(Vehicle, on_delete=models.PROTECT, related_name="warranties", verbose_name=_("vehicle"))
    order = models.ForeignKey(
        RepairOrder, on_delete=models.PROTECT, related_name="warranties", verbose_name=_("repair order")
    )
    line = models.ForeignKey(RepairLine, on_delete=models.PROTECT, related_name="+", verbose_name=_("line"))
    description = models.CharField(_("description"), max_length=255)
    start = models.DateField(_("from"))
    end = models.DateField(_("until"))
    km_limit = models.PositiveIntegerField(_("up to (km)"), null=True, blank=True)

    class Meta:
        ordering = ["-end"]


class WarrantyClaim(VModel):
    """Customer comes back under warranty: decided, then repaired free of charge in a new order."""

    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        ACCEPTED = "accepted", _("Accepted")
        REFUSED = "refused", _("Refused")

    FINAL = ("accepted", "refused")
    warranty = models.ForeignKey(Warranty, on_delete=models.PROTECT, related_name="claims", verbose_name=_("warranty"))
    date = models.DateField(_("claimed on"))
    mileage = models.PositiveIntegerField(_("mileage"))
    description = models.TextField(_("problem"))
    order = models.ForeignKey(
        RepairOrder,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        editable=False,
        verbose_name=_("repair order"),
    )
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OPEN, editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class ServiceReminder(VModel):
    """Service due by date or mileage, sent to the owner and followed until a booking (RG17)."""

    class Status(models.TextChoices):
        PENDING = "pending", _("To send")
        SENT = "sent", _("Sent")
        BOOKED = "booked", _("Booked")
        DISMISSED = "dismissed", _("Dismissed")

    FINAL = ("booked", "dismissed")
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name="reminders", verbose_name=_("vehicle"))
    due_date = models.DateField(_("due on"), null=True, blank=True)
    due_km = models.PositiveIntegerField(_("due at (km)"), null=True, blank=True)
    reason = models.CharField(_("reason"), max_length=200)
    sent_at = models.DateTimeField(_("sent at"), null=True, blank=True, editable=False)
    status = models.CharField(
        _("status"), max_length=10, choices=Status.choices, default=Status.PENDING, editable=False
    )
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        ordering = ["due_date"]


class RecallCampaign(VReference):
    """Manufacturer recall: vehicles matched by make, model, years and VIN prefix (RG18)."""

    make = models.CharField(_("make"), max_length=60)
    model = models.CharField(_("model"), max_length=60, blank=True)
    year_from = models.PositiveSmallIntegerField(_("from year"), null=True, blank=True)
    year_to = models.PositiveSmallIntegerField(_("to year"), null=True, blank=True)
    vin_prefix = models.CharField(_("VIN prefix"), max_length=11, blank=True)
    operation = models.ForeignKey(
        Operation, null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name=_("operation")
    )
    reference = models.CharField(_("manufacturer reference"), max_length=60, blank=True)
    ends_on = models.DateField(_("ends on"), null=True, blank=True)

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="garage_recall_code")]


class RecallMatch(VModel):
    class Status(models.TextChoices):
        OPEN = "open", _("To notify")
        NOTIFIED = "notified", _("Owner notified")
        DONE = "done", _("Done")

    campaign = models.ForeignKey(
        RecallCampaign, on_delete=models.CASCADE, related_name="matches", verbose_name=_("campaign")
    )
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name="recalls", verbose_name=_("vehicle"))
    order = models.ForeignKey(
        RepairOrder, null=True, blank=True, on_delete=models.SET_NULL, related_name="+", editable=False
    )
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OPEN, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["campaign", "vehicle"], name="garage_recall_match")]


# ── SD07 Courtesy vehicles ────────────────────────────────────────────────────────────────────


class CourtesyVehicle(VReference):
    plate = models.CharField(_("registration plate"), max_length=20)
    make = models.CharField(_("make"), max_length=60, blank=True)
    mileage = models.PositiveIntegerField(_("mileage (km)"), default=0, editable=False)

    class Meta(VReference.Meta):
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="garage_courtesy_code")]


class CourtesyLoan(VModel):
    """Courtesy car lent during a repair; must be back before the customer's car is delivered (RG15)."""

    class Status(models.TextChoices):
        OUT = "out", _("Out")
        RETURNED = "returned", _("Returned")

    FINAL = ("returned",)
    order = models.ForeignKey(
        RepairOrder, on_delete=models.PROTECT, related_name="courtesy_loans", verbose_name=_("repair order")
    )
    vehicle = models.ForeignKey(
        CourtesyVehicle, on_delete=models.PROTECT, related_name="loans", verbose_name=_("courtesy vehicle")
    )
    driver_licence = models.CharField(_("driving licence"), max_length=40)
    out_at = models.DateTimeField(_("out at"))
    mileage_out = models.PositiveIntegerField(_("mileage out"))
    fuel_out = models.PositiveSmallIntegerField(_("fuel out (eighths)"), default=8)
    back_at = models.DateTimeField(_("back at"), null=True, blank=True, editable=False)
    mileage_back = models.PositiveIntegerField(_("mileage back"), null=True, blank=True, editable=False)
    fuel_back = models.PositiveSmallIntegerField(_("fuel back (eighths)"), null=True, blank=True, editable=False)
    damages = models.TextField(_("damages at return"), blank=True, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OUT, editable=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["vehicle"], condition=Q(status="out"), name="garage_courtesy_one_loan")
        ]


def _job_saved(sender, instance: Job, **kwargs) -> None:
    """The billed labour line follows the job (RG02); imported lazily to keep models free of services."""
    from .services import sync_job_line

    sync_job_line(instance)


models.signals.post_save.connect(_job_saved, sender=Job, dispatch_uid="garage_job_line")
