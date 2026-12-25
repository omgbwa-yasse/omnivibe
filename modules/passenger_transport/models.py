"""Passenger transport (module 64, v0.2): network (stations, lines, stops, fares, timetables), fleet (classes, seat
layouts, buses and documents), crews and driving time, trips with incidents and expenses, seat holds, tickets with
passenger types and baggage, parcels with tracking, station cash remittances, complaints. docs/06-classes.md."""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, money, unique_code

# ── SD01 Network ──────────────────────────────────────────────────────────────────────────────


class Station(VModel):
    code = models.SlugField(_("code"), max_length=20)
    name = models.CharField(_("name"), max_length=120)
    city = models.CharField(_("city"), max_length=120)
    address = models.CharField(_("address"), max_length=200, blank=True)
    phone = models.CharField(_("phone"), max_length=30, blank=True)
    parcel_desk = models.BooleanField(_("parcel desk"), default=True)

    class Meta:
        constraints = [unique_code("pt_station")]

    def __str__(self) -> str:
        return self.name


class Line(VModel):
    code = models.CharField(_("code"), max_length=20)
    name = models.CharField(_("name"), max_length=150)
    distance_km = models.PositiveIntegerField(_("distance (km)"), null=True, blank=True)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        constraints = [unique_code("pt_line")]

    def __str__(self) -> str:
        return self.name


class LineStop(VModel):
    line = models.ForeignKey(Line, on_delete=models.CASCADE, related_name="stops")
    station = models.ForeignKey(Station, on_delete=models.PROTECT, related_name="+")
    order = models.PositiveSmallIntegerField(_("order"))
    minutes_from_start = models.PositiveIntegerField(_("minutes after departure"), default=0)

    class Meta:
        ordering = ["line", "order"]
        constraints = [
            models.UniqueConstraint(fields=["line", "order"], name="pt_stop_order"),
            models.UniqueConstraint(fields=["line", "station"], name="pt_stop_station"),
        ]

    def __str__(self) -> str:
        return f"{self.line.code} {self.order}. {self.station}"


class Fare(VModel):
    """Approved fare of a segment (standard class); other classes apply their coefficient (RG03)."""

    line = models.ForeignKey(Line, on_delete=models.CASCADE, related_name="fares")
    origin = models.ForeignKey(Station, on_delete=models.PROTECT, related_name="+")
    destination = models.ForeignKey(Station, on_delete=models.PROTECT, related_name="+")
    price = money("price")
    approved_ref = models.CharField(_("approval reference"), max_length=60, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["line", "origin", "destination"], name="pt_fare_unique")]


# ── SD02 Fleet ────────────────────────────────────────────────────────────────────────────────


class TravelClass(VReference):
    """Travel class (standard, classic, VIP): fare coefficient and included baggage."""

    coefficient = models.DecimalField(_("fare coefficient"), max_digits=4, decimal_places=2, default=1)
    free_baggage_kg = models.PositiveSmallIntegerField(_("free baggage (kg)"), default=20)

    class Meta(VReference.Meta):
        constraints = [unique_code("pt_travelclass")]


class SeatLayout(VReference):
    """Seat plan: rows × seats per row, seats not sold (driver, guide)."""

    rows = models.PositiveSmallIntegerField(_("rows"))
    per_row = models.PositiveSmallIntegerField(_("seats per row"), default=4)
    blocked = models.JSONField(_("seats not sold"), default=list, blank=True, help_text="[1, 2]")

    class Meta(VReference.Meta):
        constraints = [unique_code("pt_seatlayout")]

    def seat_numbers(self) -> list[int]:
        return [n for n in range(1, self.rows * self.per_row + 1) if n not in set(self.blocked or [])]


class Bus(VModel):
    class Status(models.TextChoices):
        IN_SERVICE = "in_service", _("In service")
        MAINTENANCE = "maintenance", _("In maintenance")
        RETIRED = "retired", _("Retired")

    FINAL = ("retired",)
    plate = models.CharField(_("plate"), max_length=20)
    seats = models.PositiveSmallIntegerField(_("passenger seats"))
    comfort = models.CharField(
        _("class"), max_length=10, default="standard", choices=[("standard", _("Standard")), ("vip", _("VIP"))]
    )
    travel_class = models.ForeignKey(
        TravelClass, null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name=_("travel class")
    )
    layout = models.ForeignKey(
        SeatLayout, null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name=_("seat layout")
    )
    make = models.CharField(_("make"), max_length=60, blank=True)
    parcel_capacity_kg = models.PositiveIntegerField(_("parcel capacity (kg)"), default=500)
    mileage = models.PositiveIntegerField(_("mileage"), default=0)
    garage_order_ref = models.CharField(_("repair order"), max_length=60, blank=True, editable=False)
    status = models.CharField(
        _("status"), max_length=12, choices=Status.choices, default=Status.IN_SERVICE, editable=False
    )
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "plate"], name="pt_bus_plate")]

    def __str__(self) -> str:
        return self.plate

    def seat_numbers(self) -> list[int]:
        return self.layout.seat_numbers() if self.layout_id else list(range(1, self.seats + 1))


class BusDocument(VModel):
    """Insurance, technical inspection, transport licence of a bus, with its validity (RG12)."""

    class Kind(models.TextChoices):
        INSURANCE = "insurance", _("Insurance")
        INSPECTION = "inspection", _("Technical inspection")
        LICENCE = "licence", _("Transport licence")

    bus = models.ForeignKey(Bus, on_delete=models.CASCADE, related_name="documents")
    kind = models.CharField(_("kind"), max_length=12, choices=Kind.choices)
    reference = models.CharField(_("reference"), max_length=60, blank=True)
    valid_until = models.DateField(_("valid until"))

    class Meta:
        ordering = ["bus", "kind", "-valid_until"]


# ── SD03 Crews and driving time ───────────────────────────────────────────────────────────────


class CrewMember(VModel):
    """Driver or attendant: licence and medical fitness checked at assignment (RG10)."""

    class Role(models.TextChoices):
        DRIVER = "driver", _("Driver")
        ATTENDANT = "attendant", _("Attendant")

    contact = models.ForeignKey(
        "omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    full_name = models.CharField(_("full name"), max_length=150)
    role = models.CharField(_("role"), max_length=10, choices=Role.choices, default=Role.DRIVER)
    licence_number = models.CharField(_("driving licence"), max_length=40, blank=True)
    licence_category = models.CharField(_("licence category"), max_length=10, blank=True, help_text="D, D1, DE…")
    licence_expires = models.DateField(_("licence expiry"), null=True, blank=True)
    medical_until = models.DateField(_("medically fit until"), null=True, blank=True)
    phone = models.CharField(_("phone"), max_length=30, blank=True)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        ordering = ["full_name"]

    def __str__(self) -> str:
        return self.full_name


class Timetable(VModel):
    """Standard departure (horaire-type): generates the trips of the coming days (RG11)."""

    line = models.ForeignKey(Line, on_delete=models.PROTECT, related_name="timetables")
    departure_time = models.TimeField(_("departure time"))
    weekdays = models.CharField(_("days (1 = Monday)"), max_length=7, default="1234567")
    bus = models.ForeignKey(
        Bus, null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name=_("usual bus")
    )
    valid_from = models.DateField(_("valid from"))
    valid_until = models.DateField(_("valid until"), null=True, blank=True)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        ordering = ["line", "departure_time"]

    def __str__(self) -> str:
        return f"{self.line.code} {self.departure_time:%H:%M}"


class Trip(VModel):
    class Status(models.TextChoices):
        SCHEDULED = "scheduled", _("Scheduled")
        BOARDING = "boarding", _("Boarding")
        DEPARTED = "departed", _("Departed")
        ARRIVED = "arrived", _("Arrived")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("arrived", "cancelled")
    line = models.ForeignKey(Line, on_delete=models.PROTECT, related_name="trips")
    bus = models.ForeignKey(Bus, on_delete=models.PROTECT, related_name="trips")
    timetable = models.ForeignKey(
        Timetable, null=True, blank=True, on_delete=models.SET_NULL, related_name="trips", editable=False
    )
    driver = models.ForeignKey(
        "omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    departure = models.DateTimeField(_("departure"))
    departed_at = models.DateTimeField(_("departed at"), null=True, blank=True, editable=False)
    arrived_at = models.DateTimeField(_("arrived at"), null=True, blank=True, editable=False)
    km_out = models.PositiveIntegerField(_("km out"), null=True, blank=True, editable=False)
    km_in = models.PositiveIntegerField(_("km in"), null=True, blank=True, editable=False)
    delay_minutes = models.PositiveIntegerField(_("delay (minutes)"), default=0, editable=False)
    status = models.CharField(
        _("status"), max_length=10, choices=Status.choices, default=Status.SCHEDULED, editable=False
    )
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        ordering = ["departure"]
        indexes = [models.Index(fields=["entity", "departure"])]

    def __str__(self) -> str:
        return f"{self.line.code} {self.departure:%d/%m %H:%M}"


class TripCrew(VModel):
    """Crew member on a trip; driving minutes counted for the driving-time rules (RG10)."""

    trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name="crew")
    member = models.ForeignKey(CrewMember, on_delete=models.PROTECT, related_name="trips")
    driving_minutes = models.PositiveIntegerField(_("planned driving (minutes)"), default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["trip", "member"], name="pt_crew_once")]

    def __str__(self) -> str:
        return str(self.member)


class TripIncident(VModel):
    """Breakdown, delay, accident or control during a trip; the delay is reported to the passengers."""

    class Kind(models.TextChoices):
        DELAY = "delay", _("Delay")
        BREAKDOWN = "breakdown", _("Breakdown")
        ACCIDENT = "accident", _("Accident")
        CONTROL = "control", _("Road check")
        OTHER = "other", _("Other")

    trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name="incidents")
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.DELAY)
    occurred_at = models.DateTimeField(_("occurred at"))
    place = models.CharField(_("place"), max_length=150, blank=True)
    delay_minutes = models.PositiveIntegerField(_("delay (minutes)"), default=0)
    description = models.TextField(_("description"), blank=True)

    class Meta:
        ordering = ["-occurred_at"]


class TripExpense(VModel):
    """Expense of a trip (fuel, tolls, allowances) for the profitability report (R03)."""

    class Kind(models.TextChoices):
        FUEL = "fuel", _("Fuel")
        TOLL = "toll", _("Tolls")
        ALLOWANCE = "allowance", _("Crew allowance")
        REPAIR = "repair", _("Repair on the road")
        OTHER = "other", _("Other")

    trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name="expenses")
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.FUEL)
    amount = money("amount")
    receipt = models.CharField(_("receipt"), max_length=60, blank=True)
    description = models.CharField(_("description"), max_length=200, blank=True)


# ── SD04 Sales ────────────────────────────────────────────────────────────────────────────────


class PassengerType(VReference):
    """Passenger type with its discount (adult, child, student, senior)."""

    discount = models.DecimalField(_("discount (%)"), max_digits=5, decimal_places=2, default=0)
    proof_required = models.BooleanField(_("proof required"), default=False)

    class Meta(VReference.Meta):
        constraints = [unique_code("pt_passengertype")]


class SeatHold(VModel):
    """Seat held for a passenger before payment; released automatically after P12 minutes (RG13)."""

    class Status(models.TextChoices):
        HELD = "held", _("Held")
        SOLD = "sold", _("Sold")
        RELEASED = "released", _("Released")

    FINAL = ("sold", "released")
    trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name="holds")
    origin = models.ForeignKey(Station, on_delete=models.PROTECT, related_name="+")
    destination = models.ForeignKey(Station, on_delete=models.PROTECT, related_name="+")
    seat = models.PositiveSmallIntegerField(_("seat"))
    passenger_name = models.CharField(_("passenger"), max_length=150)
    passenger_phone = models.CharField(_("phone"), max_length=40, blank=True)
    expires_at = models.DateTimeField(_("held until"), editable=False)
    ticket = models.ForeignKey(
        "Ticket", null=True, blank=True, on_delete=models.SET_NULL, related_name="+", editable=False
    )
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.HELD, editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class Ticket(VModel):
    class Status(models.TextChoices):
        PAID = "paid", _("Paid")
        BOARDED = "boarded", _("Boarded")
        CANCELLED = "cancelled", _("Cancelled")
        NO_SHOW = "no_show", _("No show")

    FINAL = ("boarded", "cancelled", "no_show")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    trip = models.ForeignKey(Trip, on_delete=models.PROTECT, related_name="tickets")
    origin = models.ForeignKey(Station, on_delete=models.PROTECT, related_name="+")
    destination = models.ForeignKey(Station, on_delete=models.PROTECT, related_name="+")
    passenger_name = models.CharField(_("passenger"), max_length=150)
    passenger_phone = models.CharField(_("phone"), max_length=40, blank=True)
    id_document = models.CharField(_("identity document"), max_length=60, blank=True)
    passenger_type = models.ForeignKey(
        PassengerType,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("passenger type"),
    )
    seat = models.PositiveSmallIntegerField(_("seat"))
    price = money("price", editable=False)
    refunded = money("refunded", editable=False)
    sold_at_station = models.ForeignKey(
        Station,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        editable=False,
        verbose_name=_("sold at"),
    )
    channel = models.CharField(
        _("channel"),
        max_length=10,
        default="counter",
        editable=False,
        choices=[("counter", _("Counter")), ("online", _("Online")), ("agent", _("Agent"))],
    )
    sale_ref = models.CharField(_("sale (POS ticket or invoice)"), max_length=40, blank=True, editable=False)
    remittance = models.ForeignKey(
        "CashRemittance", null=True, blank=True, on_delete=models.SET_NULL, related_name="tickets", editable=False
    )
    boarded_at = models.DateTimeField(_("boarded at"), null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PAID, editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        indexes = [models.Index(fields=["trip", "seat"])]

    def __str__(self) -> str:
        return self.number or f"#{self.pk}"


class Baggage(VModel):
    """Checked baggage of a ticket: tag, weight; excess beyond the class allowance is charged (RG14)."""

    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="baggage")
    tag = models.CharField(_("tag"), max_length=20, editable=False)
    pieces = models.PositiveSmallIntegerField(_("pieces"), default=1)
    weight_kg = models.DecimalField(_("weight kg"), max_digits=7, decimal_places=2)
    excess_fee = money("excess fee", editable=False)
    sale_ref = models.CharField(_("sale"), max_length=40, blank=True, editable=False)

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(weight_kg__gt=0), name="pt_baggage_weight")]

    def __str__(self) -> str:
        return self.tag


# ── SD05 Parcels ──────────────────────────────────────────────────────────────────────────────


class Parcel(VModel):
    class Status(models.TextChoices):
        REGISTERED = "registered", _("Registered")
        LOADED = "loaded", _("Loaded")
        ARRIVED = "arrived", _("Arrived at destination")
        DELIVERED = "delivered", _("Handed to the receiver")
        RETURNED = "returned", _("Returned to sender")

    FINAL = ("delivered", "returned")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    trip = models.ForeignKey(Trip, null=True, blank=True, on_delete=models.PROTECT, related_name="parcels")
    sender = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    receiver_name = models.CharField(_("receiver"), max_length=150)
    receiver_phone = models.CharField(_("receiver phone"), max_length=40)
    origin = models.ForeignKey(Station, on_delete=models.PROTECT, related_name="+")
    destination = models.ForeignKey(Station, on_delete=models.PROTECT, related_name="+")
    description = models.CharField(_("content"), max_length=255)
    weight_kg = models.DecimalField(_("weight kg"), max_digits=8, decimal_places=2)
    declared_value = money("declared value")
    price = money("price", editable=False)
    storage_fee = money("storage fee", editable=False)
    pickup_code = models.CharField(_("pickup code"), max_length=8, editable=False)
    invoice = models.ForeignKey(
        "omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT, related_name="+", editable=False
    )
    arrived_at = models.DateTimeField(_("arrived at"), null=True, blank=True, editable=False)
    delivered_at = models.DateTimeField(_("delivered at"), null=True, blank=True, editable=False)
    status = models.CharField(
        _("status"), max_length=10, choices=Status.choices, default=Status.REGISTERED, editable=False
    )
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(weight_kg__gt=0), name="pt_parcel_weight")]

    def __str__(self) -> str:
        return self.number or f"#{self.pk}"


class ParcelEvent(VModel):
    """Tracking step of a parcel (registered, loaded, arrived, delivered, returned), at which station."""

    parcel = models.ForeignKey(Parcel, on_delete=models.CASCADE, related_name="events")
    status = models.CharField(_("status"), max_length=10, choices=Parcel.Status.choices)
    station = models.ForeignKey(Station, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    at = models.DateTimeField(_("at"))
    note = models.CharField(_("note"), max_length=200, blank=True)

    class Meta:
        ordering = ["parcel", "at"]


# ── SD06 Station cash and customer care ───────────────────────────────────────────────────────


class CashRemittance(VModel):
    """Daily remittance of a station: expected from the tickets, parcels and baggage sold, declared, gap (RG15)."""

    class Status(models.TextChoices):
        OPEN = "open", _("To check")
        VALIDATED = "validated", _("Validated")
        DISPUTED = "disputed", _("Gap to explain")

    FINAL = ("validated",)
    station = models.ForeignKey(Station, on_delete=models.PROTECT, related_name="remittances")
    day = models.DateField(_("day"))
    agent = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("agent"),
    )
    expected = money("expected", editable=False)
    declared = money("declared")
    gap = money("gap", editable=False)
    bank_ref = models.CharField(_("deposit reference"), max_length=60, blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OPEN, editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["station", "day", "agent"], name="pt_remittance_once")]

    def __str__(self) -> str:
        return f"{self.station} {self.day:%d/%m/%Y}"


class Complaint(VModel):
    """Passenger or sender complaint: delay, lost baggage or parcel, behaviour; compensation if granted."""

    class Kind(models.TextChoices):
        DELAY = "delay", _("Delay or cancellation")
        BAGGAGE = "baggage", _("Baggage")
        PARCEL = "parcel", _("Parcel")
        BEHAVIOUR = "behaviour", _("Staff behaviour")
        OTHER = "other", _("Other")

    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        ANSWERED = "answered", _("Answered")
        CLOSED = "closed", _("Closed")

    FINAL = ("closed",)
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.OTHER)
    ticket = models.ForeignKey(Ticket, null=True, blank=True, on_delete=models.PROTECT, related_name="complaints")
    parcel = models.ForeignKey(Parcel, null=True, blank=True, on_delete=models.PROTECT, related_name="complaints")
    customer_name = models.CharField(_("customer"), max_length=150)
    customer_phone = models.CharField(_("phone"), max_length=40, blank=True)
    description = models.TextField(_("description"))
    answer = models.TextField(_("answer"), blank=True)
    compensation = money("compensation")
    due_on = models.DateField(_("answer due on"), null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OPEN, editable=False)
    status_reason = models.TextField(blank=True, editable=False)
