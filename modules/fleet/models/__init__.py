"""Models of module 36 (docs/06-classes.md). States change only through `services`."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.core.models import OmniModel, OmniReferenceModel, Unit

USER = settings.AUTH_USER_MODEL
MONEY = {"max_digits": 14, "decimal_places": 2}


class VehicleType(OmniReferenceModel):
    """T1 — the type carries the licence category required and default capacities."""
    licence_category = models.CharField(max_length=8, blank=True)
    capacity_kg = models.PositiveIntegerField(null=True, blank=True)
    capacity_m3 = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)

    class Meta(OmniReferenceModel.Meta):
        verbose_name = _("vehicle type")

    def in_use(self) -> bool:
        return self.vehicles.exists()


class DocumentType(OmniReferenceModel):
    mandatory = models.BooleanField(default=False)

    class Meta(OmniReferenceModel.Meta):
        verbose_name = _("vehicle document type")

    def in_use(self) -> bool:
        return self.documents.exists()


class Zone(OmniReferenceModel):
    fee = models.DecimalField(_("delivery fee"), null=True, blank=True, **MONEY)            # add-on fleet_billing
    fee_per_kg = models.DecimalField(_("fee per kg"), null=True, blank=True, **MONEY)

    class Meta(OmniReferenceModel.Meta):
        verbose_name = _("delivery zone")

    def in_use(self) -> bool:
        return self.deliveries.exists()


class Energy(models.TextChoices):
    DIESEL = "diesel", _("Diesel")
    PETROL = "petrol", _("Petrol")
    ELECTRIC = "electric", _("Electric")
    HYBRID = "hybrid", _("Hybrid")
    GAS = "gas", _("Gas")
    OTHER = "other", _("Other")


class Vehicle(OmniModel):
    """F02 — a vehicle of the company's fleet."""
    class Status(models.TextChoices):
        AVAILABLE = "available", _("Available")
        UNAVAILABLE = "unavailable", _("Unavailable")
        RETIRED = "retired", _("Retired")

    plate = models.CharField(max_length=20)
    type = models.ForeignKey(VehicleType, on_delete=models.PROTECT, related_name="vehicles")
    make = models.CharField(max_length=60, blank=True)
    model = models.CharField(max_length=60, blank=True)
    year = models.PositiveSmallIntegerField(null=True, blank=True)
    vin = models.CharField(max_length=17, blank=True)
    energy = models.CharField(max_length=10, choices=Energy.choices, default=Energy.DIESEL)
    capacity_kg = models.PositiveIntegerField(null=True, blank=True)
    capacity_m3 = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)
    reference_consumption = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True,
                                                help_text=_("Litres per 100 km"))
    odometer = models.PositiveIntegerField(default=0)
    unit = models.ForeignKey(Unit, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    default_driver = models.ForeignKey("Driver", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.AVAILABLE)
    status_reason = models.CharField(max_length=300, blank=True)
    retired_on = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["plate"]
        constraints = [models.UniqueConstraint(fields=["entity", "plate"], name="fleet_vehicle_plate")]

    def __str__(self) -> str:
        return self.plate


class Driver(OmniModel):
    """F03 — a user who drives, with their licence."""
    user = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+")
    licence_number = models.CharField(max_length=40, blank=True)
    licence_categories = models.JSONField(default=list, blank=True)
    licence_expires_on = models.DateField(null=True, blank=True)
    phone = models.CharField(max_length=40, blank=True)
    is_active = models.BooleanField(default=True)
    last_reminder = models.DateField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "user"], name="fleet_driver_user")]

    @property
    def name(self) -> str:
        return self.user.get_full_name() or self.user.username

    def __str__(self) -> str:
        return self.name


class VehicleDocument(OmniModel):
    """F04 — insurance, inspection, registration… The latest of a type is the one in force."""
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name="documents")
    type = models.ForeignKey(DocumentType, on_delete=models.PROTECT, related_name="documents")
    reference = models.CharField(max_length=80, blank=True)
    issuer = models.CharField(max_length=120, blank=True)
    issued_on = models.DateField(null=True, blank=True)
    expires_on = models.DateField(null=True, blank=True)
    cost = models.DecimalField(null=True, blank=True, **MONEY)
    last_reminder = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-expires_on"]


class OdometerReading(OmniModel):
    class Source(models.TextChoices):
        MANUAL = "manual", _("Manual")
        FUEL = "fuel", _("Fuel")
        ROUND_START = "round_start", _("Round start")
        ROUND_END = "round_end", _("Round end")
        SERVICE = "service", _("Service")

    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name="readings")
    at = models.DateTimeField()
    km = models.PositiveIntegerField()
    source = models.CharField(max_length=12, choices=Source.choices, default=Source.MANUAL)

    class Meta:
        ordering = ["-at"]


class FuelEntry(OmniModel):
    """F06 — a refuel; consumption computed on full tanks (RG10)."""
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name="fuel")
    driver = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    on = models.DateField()
    litres = models.DecimalField(max_digits=7, decimal_places=2)
    amount = models.DecimalField(**MONEY)
    odometer = models.PositiveIntegerField()
    full_tank = models.BooleanField(default=True)
    station = models.CharField(max_length=120, blank=True)
    consumption = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    anomaly = models.BooleanField(default=False)

    class Meta:
        ordering = ["-on", "-odometer"]


class Expense(OmniModel):
    class Kind(models.TextChoices):
        TOLL = "toll", _("Toll")
        PARKING = "parking", _("Parking")
        REPAIR = "repair", _("Repair")
        WASH = "wash", _("Wash")
        FINE = "fine", _("Fine")
        OTHER = "other", _("Other")

    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name="expenses")
    on = models.DateField()
    kind = models.CharField(max_length=10, choices=Kind.choices)
    amount = models.DecimalField(**MONEY)
    label = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-on"]


class Incident(OmniModel):
    """F07 — accident, breakdown, theft or fine (ISO 39001 follow-up)."""
    class Kind(models.TextChoices):
        ACCIDENT = "accident", _("Accident")
        BREAKDOWN = "breakdown", _("Breakdown")
        THEFT = "theft", _("Theft")
        FINE = "fine", _("Traffic fine")

    class Severity(models.TextChoices):
        MINOR = "minor", _("Minor")
        MAJOR = "major", _("Major")
        SEVERE = "severe", _("Severe")

    class Liability(models.TextChoices):
        UNKNOWN = "unknown", _("Unknown")
        OURS = "ours", _("Our driver")
        THIRD_PARTY = "third_party", _("Third party")

    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        CLOSED = "closed", _("Closed")

    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name="incidents")
    driver = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    at = models.DateTimeField()
    kind = models.CharField(max_length=10, choices=Kind.choices)
    severity = models.CharField(max_length=8, choices=Severity.choices, default=Severity.MINOR)
    liability = models.CharField(max_length=12, choices=Liability.choices, default=Liability.UNKNOWN)
    description = models.TextField()
    cost = models.DecimalField(null=True, blank=True, **MONEY)
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.OPEN)
    closed_at = models.DateTimeField(null=True, blank=True)
    closing_note = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["-at"]


class Service(OmniModel):
    """F08 — periodic maintenance by km and/or months (RG11)."""
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name="services")
    label = models.CharField(max_length=120)
    interval_km = models.PositiveIntegerField(null=True, blank=True)
    interval_months = models.PositiveSmallIntegerField(null=True, blank=True)
    last_done_on = models.DateField(null=True, blank=True)
    last_done_km = models.PositiveIntegerField(null=True, blank=True)
    next_due_km = models.PositiveIntegerField(null=True, blank=True)
    next_due_on = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    last_reminder = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["next_due_on", "label"]


class Round(OmniModel):
    """F10 — a delivery round: one vehicle, one driver, one date (T4)."""
    class Status(models.TextChoices):
        PLANNED = "planned", _("Planned")
        IN_PROGRESS = "in_progress", _("In progress")
        COMPLETED = "completed", _("Completed")
        CANCELLED = "cancelled", _("Cancelled")

    ACTIVE = (Status.PLANNED, Status.IN_PROGRESS)

    number = models.CharField(max_length=40)
    date = models.DateField()
    vehicle = models.ForeignKey(Vehicle, on_delete=models.PROTECT, related_name="rounds")
    driver = models.ForeignKey(Driver, on_delete=models.PROTECT, related_name="rounds")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PLANNED)
    start_km = models.PositiveIntegerField(null=True, blank=True)
    end_km = models.PositiveIntegerField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    notes = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["-date", "-number"]
        constraints = [models.UniqueConstraint(fields=["entity", "number"], name="fleet_round_number")]

    def __str__(self) -> str:
        return self.number


class Delivery(OmniModel):
    """F09/F11 — a delivery to a recipient, with its proof (T8) or its failure reason."""
    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        PLANNED = "planned", _("Planned")
        OUT = "out", _("Out for delivery")
        DELIVERED = "delivered", _("Delivered")
        FAILED = "failed", _("Failed")
        CANCELLED = "cancelled", _("Cancelled")

    class Reason(models.TextChoices):
        ABSENT = "absent", _("Recipient absent")
        ADDRESS = "address", _("Address not found")
        REFUSED = "refused", _("Refused")
        DAMAGED = "damaged", _("Damaged goods")
        OTHER = "other", _("Other")

    EDITABLE = (Status.PENDING, Status.PLANNED)

    number = models.CharField(max_length=40)
    tracking_code = models.CharField(max_length=24, unique=True)
    contact = models.ForeignKey("omni_contacts.Contact", null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="+")
    recipient_name = models.CharField(max_length=200)
    recipient_phone = models.CharField(max_length=40, blank=True)
    address = models.CharField(max_length=300)
    zone = models.ForeignKey(Zone, null=True, blank=True, on_delete=models.PROTECT, related_name="deliveries")
    planned_on = models.DateField()
    window = models.CharField(max_length=40, blank=True)
    packages = models.PositiveSmallIntegerField(default=1)
    weight_kg = models.DecimalField(max_digits=9, decimal_places=2, default=0)
    volume_m3 = models.DecimalField(max_digits=7, decimal_places=3, default=0)
    origin = models.CharField(max_length=80, blank=True)
    instructions = models.CharField(max_length=500, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    round = models.ForeignKey(Round, null=True, blank=True, on_delete=models.SET_NULL, related_name="deliveries")
    sequence = models.PositiveSmallIntegerField(default=0)
    attempts = models.PositiveSmallIntegerField(default=0)
    delivered_at = models.DateTimeField(null=True, blank=True)
    received_by = models.CharField(max_length=120, blank=True)
    signature_image = models.TextField(blank=True)
    proof_hash = models.CharField(max_length=64, blank=True)
    failure_reason = models.CharField(max_length=10, choices=Reason.choices, blank=True)
    failure_note = models.CharField(max_length=300, blank=True)
    fee = models.DecimalField(null=True, blank=True, **MONEY)          # add-on fleet_billing
    invoice_ref = models.CharField(max_length=40, blank=True)

    class Meta:
        ordering = ["planned_on", "sequence", "number"]
        constraints = [models.UniqueConstraint(fields=["entity", "number"], name="fleet_delivery_number")]
        indexes = [models.Index(fields=["entity", "status", "planned_on"])]

    def __str__(self) -> str:
        return self.number


class DeliveryEvent(OmniModel):
    delivery = models.ForeignKey(Delivery, on_delete=models.CASCADE, related_name="events")
    at = models.DateTimeField(auto_now_add=True)
    actor = models.ForeignKey(USER, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    status = models.CharField(max_length=10, blank=True)
    text = models.CharField(max_length=500)

    class Meta:
        ordering = ["at"]


class VehiclePosition(OmniModel):
    """Add-on fleet_gps — a position reported by a tracker, the driver's phone or entered by hand."""
    class Source(models.TextChoices):
        DEVICE = "device", _("GPS tracker")
        PHONE = "phone", _("Driver's phone")
        MANUAL = "manual", _("Entered by hand")

    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name="positions")
    at = models.DateTimeField()
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    speed_kmh = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    source = models.CharField(max_length=8, choices=Source.choices, default=Source.PHONE)

    class Meta:
        ordering = ["-at"]
        indexes = [models.Index(fields=["vehicle", "-at"])]
        constraints = [models.CheckConstraint(condition=Q(latitude__range=(-90, 90), longitude__range=(-180, 180)),
                                              name="fleet_position_range")]
