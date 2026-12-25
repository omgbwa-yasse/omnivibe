"""Vehicle rental (module 63, v0.2): branches and one-way routes, categories, seasons and duration bands,
options and insurances, fleet and its documents, drivers, reservations, agreements with additional drivers,
options and extensions, inspections and damages, deposits, traffic fines, transfers, downtimes, incidents.
docs/06-classes.md."""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, money, unique_code

# ── SD01 Network and tariffs (references) ─────────────────────────────────────────────────────


class Branch(VReference):
    """Rental branch (agence): where vehicles are picked up and returned."""

    address = models.CharField(_("address"), max_length=200, blank=True)
    phone = models.CharField(_("phone"), max_length=30, blank=True)
    opening_hours = models.CharField(_("opening hours"), max_length=120, blank=True)

    class Meta(VReference.Meta):
        constraints = [unique_code("vr_branch")]


class BranchRoute(VModel):
    """One-way rental allowed between two branches, with its fee (RG10)."""

    origin = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="routes_out")
    destination = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="routes_in")
    fee = money("one-way fee")
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["origin", "destination"], name="vr_route_once"),
            models.CheckConstraint(condition=~Q(origin=models.F("destination")), name="vr_route_distinct"),
        ]

    def __str__(self) -> str:
        return f"{self.origin} → {self.destination}"


class Category(VReference):
    """Rental category (T1): it carries the tariff, the excess and the driver conditions."""

    acriss = models.CharField(_("ACRISS code"), max_length=4, blank=True, help_text=_("e.g. ECMR, IFAR"))
    seats = models.PositiveSmallIntegerField(_("seats"), default=5)
    transmission = models.CharField(
        _("transmission"), max_length=10, choices=[("manual", _("Manual")), ("auto", _("Automatic"))], default="manual"
    )
    daily_rate = money("daily rate")
    km_per_day = models.PositiveIntegerField(_("km included per day"), default=200)
    extra_km_rate = money("price per extra km")
    deposit = money("deposit")
    excess = money("excess (franchise)")
    min_driver_age = models.PositiveSmallIntegerField(_("minimum driver age"), default=21)
    min_licence_years = models.PositiveSmallIntegerField(_("minimum years of licence"), null=True, blank=True)

    class Meta(VReference.Meta):
        constraints = [unique_code("vr_category")]


class Season(VReference):
    """Season: a period whose days are priced with a multiplier (RG08)."""

    starts_on = models.DateField(_("starts on"))
    ends_on = models.DateField(_("ends on"))
    multiplier = models.DecimalField(_("rate multiplier (%)"), max_digits=6, decimal_places=2, default=100)

    class Meta(VReference.Meta):
        constraints = [
            unique_code("vr_season"),
            models.CheckConstraint(condition=Q(ends_on__gte=models.F("starts_on")), name="vr_season_dates"),
        ]


class DurationBand(VReference):
    """Long-rental discount: from `min_days` days on, the daily rate is reduced (RG08)."""

    min_days = models.PositiveSmallIntegerField(_("from (days)"))
    discount = models.DecimalField(_("discount (%)"), max_digits=5, decimal_places=2, default=0)

    class Meta(VReference.Meta):
        constraints = [unique_code("vr_durationband")]


class Extra(VReference):
    """Option or insurance sold with the rental (child seat, GPS, driver, CDW…)."""

    class Kind(models.TextChoices):
        EQUIPMENT = "equipment", _("Equipment")
        INSURANCE = "insurance", _("Insurance")
        SERVICE = "service", _("Service")

    class Pricing(models.TextChoices):
        PER_DAY = "per_day", _("Per day")
        PER_RENTAL = "per_rental", _("Per rental")

    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.EQUIPMENT)
    pricing = models.CharField(_("pricing"), max_length=10, choices=Pricing.choices, default=Pricing.PER_DAY)
    price = money("price")
    max_days = models.PositiveSmallIntegerField(_("days charged at most"), null=True, blank=True)
    excess_after = money("excess with this insurance", null=True, blank=True)
    quantity = models.PositiveSmallIntegerField(_("units owned"), null=True, blank=True)

    class Meta(VReference.Meta):
        constraints = [unique_code("vr_extra")]


class DamageType(VReference):
    """Damage catalogue: usual damages and their flat repair cost."""

    zone = models.CharField(_("zone"), max_length=60, blank=True)
    cost = money("flat cost")

    class Meta(VReference.Meta):
        constraints = [unique_code("vr_damagetype")]


# ── SD02 Fleet ────────────────────────────────────────────────────────────────────────────────


class FleetVehicle(VModel):
    class Status(models.TextChoices):
        AVAILABLE = "available", _("Available")
        RENTED = "rented", _("Rented")
        TRANSFER = "transfer", _("In transfer")
        MAINTENANCE = "maintenance", _("In maintenance")
        RETIRED = "retired", _("Retired")

    FINAL = ("retired",)
    plate = models.CharField(_("plate"), max_length=20)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="vehicles")
    branch = models.ForeignKey(
        Branch,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="vehicles",
        verbose_name=_("rental branch"),
    )
    make = models.CharField(_("make"), max_length=60)
    model = models.CharField(_("model"), max_length=60, blank=True)
    vin = models.CharField(_("VIN"), max_length=17, blank=True)
    year = models.PositiveSmallIntegerField(_("year"), null=True, blank=True)
    colour = models.CharField(_("colour"), max_length=30, blank=True)
    acquired_on = models.DateField(_("in fleet since"), null=True, blank=True)
    mileage = models.PositiveIntegerField(_("mileage"), default=0, editable=False)
    fuel_eighths = models.PositiveSmallIntegerField(_("fuel (eighths)"), default=8, editable=False)
    next_service_km = models.PositiveIntegerField(_("next service at (km)"), null=True, blank=True)
    insurance_until = models.DateField(_("insured until"), null=True, blank=True)
    status = models.CharField(
        _("status"), max_length=12, choices=Status.choices, default=Status.AVAILABLE, editable=False
    )
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        ordering = ["plate"]
        constraints = [models.UniqueConstraint(fields=["entity", "plate"], name="vr_vehicle_plate")]

    def __str__(self) -> str:
        return self.plate


class VehicleDocument(VModel):
    """Insurance, technical inspection, registration or permit of a vehicle, with its validity (RG12)."""

    class Kind(models.TextChoices):
        INSURANCE = "insurance", _("Insurance")
        INSPECTION = "inspection", _("Technical inspection")
        REGISTRATION = "registration", _("Registration")
        PERMIT = "permit", _("Transport permit")

    vehicle = models.ForeignKey(FleetVehicle, on_delete=models.CASCADE, related_name="documents")
    kind = models.CharField(_("kind"), max_length=12, choices=Kind.choices)
    reference = models.CharField(_("reference"), max_length=60, blank=True)
    issuer = models.CharField(_("issuer"), max_length=120, blank=True)
    valid_from = models.DateField(_("valid from"), null=True, blank=True)
    valid_until = models.DateField(_("valid until"))

    class Meta:
        ordering = ["vehicle", "kind", "-valid_until"]

    def __str__(self) -> str:
        return f"{self.get_kind_display()} {self.reference}".strip()


# ── SD03 Customers and drivers ────────────────────────────────────────────────────────────────


class Driver(VModel):
    """Driver file: identity and licence, checked at every rental (RG02, RG11). Personal data (module 125)."""

    contact = models.ForeignKey(
        "omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    full_name = models.CharField(_("full name"), max_length=150)
    birth_date = models.DateField(_("birth date"))
    licence_number = models.CharField(_("driving licence"), max_length=40)
    licence_country = models.CharField(_("licence country"), max_length=2, default="CM")
    licence_issued = models.DateField(_("licence issued on"), null=True, blank=True)
    licence_expires = models.DateField(_("licence expiry"))
    id_document = models.CharField(_("identity document"), max_length=60, blank=True)
    phone = models.CharField(_("phone"), max_length=30, blank=True)
    blacklisted = models.BooleanField(_("refused"), default=False, editable=False)
    blacklist_reason = models.TextField(_("reason of refusal"), blank=True, editable=False)

    class Meta:
        ordering = ["full_name"]
        constraints = [models.UniqueConstraint(fields=["entity", "licence_number"], name="vr_driver_licence")]

    def __str__(self) -> str:
        return self.full_name


# ── SD04 Reservations and agreements ──────────────────────────────────────────────────────────


class Reservation(VModel):
    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        CONFIRMED = "confirmed", _("Confirmed")
        CONVERTED = "converted", _("Converted into an agreement")
        CANCELLED = "cancelled", _("Cancelled")
        NO_SHOW = "no_show", _("No show")

    FINAL = ("converted", "cancelled", "no_show")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    driver = models.ForeignKey(Driver, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="+")
    vehicle = models.ForeignKey(FleetVehicle, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    branch_out = models.ForeignKey(
        Branch, null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name=_("pick-up branch")
    )
    branch_in = models.ForeignKey(
        Branch, null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name=_("return branch")
    )
    start = models.DateTimeField(_("pick-up"))
    end = models.DateTimeField(_("return"))
    extras = models.ManyToManyField(Extra, blank=True, related_name="+", verbose_name=_("options"))
    channel = models.CharField(
        _("channel"),
        max_length=10,
        default="counter",
        choices=[("counter", _("Counter")), ("phone", _("Phone")), ("online", _("Online")), ("partner", _("Partner"))],
    )
    quoted_amount = money("quoted amount", editable=False)
    status = models.CharField(
        _("status"), max_length=10, choices=Status.choices, default=Status.PENDING, editable=False
    )
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(end__gt=models.F("start")), name="vr_res_dates")]


class Agreement(VModel):
    """Rental agreement: opened at pick-up, closed at return with the final price."""

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        OPEN = "open", _("Vehicle out")
        RETURNED = "returned", _("Returned, invoiced")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("returned", "cancelled")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    reservation = models.OneToOneField(
        Reservation, null=True, blank=True, on_delete=models.PROTECT, related_name="agreement"
    )
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    contract = models.ForeignKey(
        "omni_contracts.Contract", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    driver = models.ForeignKey(Driver, null=True, blank=True, on_delete=models.PROTECT, related_name="agreements")
    vehicle = models.ForeignKey(FleetVehicle, on_delete=models.PROTECT, related_name="agreements")
    branch_out = models.ForeignKey(
        Branch, null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name=_("pick-up branch")
    )
    branch_in = models.ForeignKey(
        Branch, null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name=_("return branch")
    )
    # driver snapshot (the file may change later; the agreement keeps what was checked)
    driver_name = models.CharField(_("driver"), max_length=150)
    driver_birth_date = models.DateField(_("driver birth date"))
    licence_number = models.CharField(_("driving licence"), max_length=40)
    licence_expires = models.DateField(_("licence expiry"))
    planned_start = models.DateTimeField(_("planned pick-up"))
    planned_end = models.DateTimeField(_("planned return"))
    out_at = models.DateTimeField(_("out at"), null=True, blank=True, editable=False)
    in_at = models.DateTimeField(_("back at"), null=True, blank=True, editable=False)
    km_out = models.PositiveIntegerField(_("km out"), null=True, blank=True, editable=False)
    km_in = models.PositiveIntegerField(_("km in"), null=True, blank=True, editable=False)
    fuel_out = models.PositiveSmallIntegerField(_("fuel out"), null=True, blank=True, editable=False)
    fuel_in = models.PositiveSmallIntegerField(_("fuel in"), null=True, blank=True, editable=False)
    daily_rate = money("daily rate applied", editable=False)
    excess = money("excess applied", editable=False)
    deposit = money("deposit taken", editable=False)
    days = models.PositiveSmallIntegerField(_("days"), default=0, editable=False)
    extra_km = models.PositiveIntegerField(_("extra km"), default=0, editable=False)
    rental_amount = money("rental", editable=False)
    options_amount = money("options", editable=False)
    one_way_fee = money("one-way fee", editable=False)
    extras_amount = money("extra km, fuel, damages", editable=False)
    invoice = models.ForeignKey(
        "omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT, related_name="+", editable=False
    )
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT, editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    def __str__(self) -> str:
        return self.number or f"#{self.pk}"


class AdditionalDriver(VModel):
    """Second driver allowed on an agreement (same checks as the main driver, RG11)."""

    agreement = models.ForeignKey(Agreement, on_delete=models.CASCADE, related_name="additional_drivers")
    driver = models.ForeignKey(Driver, on_delete=models.PROTECT, related_name="+")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["agreement", "driver"], name="vr_additional_once")]

    def __str__(self) -> str:
        return str(self.driver)


class RentalExtra(VModel):
    """Option sold on an agreement; its amount is fixed at return (RG09)."""

    agreement = models.ForeignKey(Agreement, on_delete=models.CASCADE, related_name="options")
    extra = models.ForeignKey(Extra, on_delete=models.PROTECT, related_name="+")
    quantity = models.PositiveSmallIntegerField(_("quantity"), default=1)
    unit_price = money("unit price")
    amount = money("amount", editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["agreement", "extra"], name="vr_option_once")]

    def __str__(self) -> str:
        return str(self.extra)


class Extension(VModel):
    """Extension of an open agreement (prolongation), checked for availability (RG15)."""

    agreement = models.ForeignKey(Agreement, on_delete=models.CASCADE, related_name="extensions")
    previous_end = models.DateTimeField(_("previous return"), editable=False)
    new_end = models.DateTimeField(_("new return"))
    reason = models.CharField(_("reason"), max_length=200, blank=True)

    class Meta:
        ordering = ["-created_at"]


# ── SD05 Check-out, check-in, damages, deposit ───────────────────────────────────────────────


class Inspection(VModel):
    """Check-out / check-in inspection (état des lieux)."""

    agreement = models.ForeignKey(Agreement, on_delete=models.CASCADE, related_name="inspections")
    kind = models.CharField(_("kind"), max_length=4, choices=[("out", _("Check-out")), ("in", _("Check-in"))])
    km = models.PositiveIntegerField(_("odometer"))
    fuel_eighths = models.PositiveSmallIntegerField(_("fuel (eighths)"))
    damages = models.JSONField(
        _("damages"),
        default=list,
        blank=True,
        help_text='[{"zone": "front bumper", "description": "", "new": true, "cost": 0}]',
    )
    clean = models.BooleanField(_("clean"), default=True)
    signed_by_customer = models.BooleanField(_("signed by the customer"), default=False, editable=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["agreement", "kind"], name="vr_one_inspection_per_kind"),
            models.CheckConstraint(condition=Q(fuel_eighths__lte=8), name="vr_fuel_eighths"),
        ]


class Damage(VModel):
    """Damage found on a vehicle, charged to the renter within the excess (RG14), waived or repaired."""

    class Status(models.TextChoices):
        OPEN = "open", _("To decide")
        CHARGED = "charged", _("Charged")
        WAIVED = "waived", _("Waived")
        REPAIRED = "repaired", _("Repaired")

    FINAL = ("waived", "repaired")
    vehicle = models.ForeignKey(FleetVehicle, on_delete=models.PROTECT, related_name="damages")
    agreement = models.ForeignKey(Agreement, null=True, blank=True, on_delete=models.PROTECT, related_name="damage_set")
    damage_type = models.ForeignKey(DamageType, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    zone = models.CharField(_("zone"), max_length=60, blank=True)
    description = models.CharField(_("description"), max_length=200, blank=True)
    cost = money("repair cost")
    charged_amount = money("charged to the renter", editable=False)
    invoice = models.ForeignKey(
        "omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT, related_name="+", editable=False
    )
    repair_ref = models.CharField(_("repair order"), max_length=60, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OPEN, editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    def __str__(self) -> str:
        return self.description or self.zone or f"#{self.pk}"


class Deposit(VModel):
    """Deposit held for an agreement: released, or retained with a reason (RG13)."""

    class Status(models.TextChoices):
        HELD = "held", _("Held")
        RELEASED = "released", _("Released")
        RETAINED = "retained", _("Retained (all or part)")

    FINAL = ("released", "retained")
    agreement = models.OneToOneField(Agreement, on_delete=models.PROTECT, related_name="deposit_hold")
    method = models.CharField(
        _("method"),
        max_length=10,
        default="card",
        choices=[
            ("card", _("Card pre-authorisation")),
            ("cash", _("Cash")),
            ("mobile", _("Mobile money")),
            ("transfer", _("Transfer")),
        ],
    )
    amount = money("amount held")
    reference = models.CharField(_("reference"), max_length=60, blank=True)
    retained_amount = money("amount retained", editable=False)
    release_due = models.DateField(_("to release on"), null=True, blank=True, editable=False)
    closed_at = models.DateTimeField(_("closed at"), null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.HELD, editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    def __str__(self) -> str:
        return f"{self.agreement} — {self.amount}"


# ── SD06 Fines, transfers, downtimes, incidents ───────────────────────────────────────────────


class TrafficFine(VModel):
    """Traffic fine received for a fleet vehicle, matched to the agreement running at the offence (RG16)."""

    class Status(models.TextChoices):
        RECEIVED = "received", _("Received")
        RECHARGED = "recharged", _("Recharged to the renter")
        DESIGNATED = "designated", _("Driver designated")
        COMPANY = "company", _("Paid by the company")
        CONTESTED = "contested", _("Contested")

    FINAL = ("recharged", "designated", "company")
    vehicle = models.ForeignKey(FleetVehicle, on_delete=models.PROTECT, related_name="fines")
    offence_at = models.DateTimeField(_("offence at"))
    reference = models.CharField(_("notice number"), max_length=60)
    authority = models.CharField(_("authority"), max_length=120, blank=True)
    offence = models.CharField(_("offence"), max_length=200, blank=True)
    amount = money("fine")
    agreement = models.ForeignKey(
        Agreement, null=True, blank=True, on_delete=models.PROTECT, related_name="fines", editable=False
    )
    admin_fee = money("handling fee", editable=False)
    invoice = models.ForeignKey(
        "omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT, related_name="+", editable=False
    )
    status = models.CharField(
        _("status"), max_length=10, choices=Status.choices, default=Status.RECEIVED, editable=False
    )
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "reference"], name="vr_fine_reference")]

    def __str__(self) -> str:
        return self.reference


class Transfer(VModel):
    """Move of a vehicle between branches by a convoy driver (RG17)."""

    class Status(models.TextChoices):
        PLANNED = "planned", _("Planned")
        ON_ROAD = "on_road", _("On the road")
        ARRIVED = "arrived", _("Arrived")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("arrived", "cancelled")
    vehicle = models.ForeignKey(FleetVehicle, on_delete=models.PROTECT, related_name="transfers")
    origin = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="+")
    destination = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="+")
    convoy_driver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("convoy driver"),
    )
    planned_at = models.DateTimeField(_("planned at"))
    departed_at = models.DateTimeField(_("departed at"), null=True, blank=True, editable=False)
    arrived_at = models.DateTimeField(_("arrived at"), null=True, blank=True, editable=False)
    km_out = models.PositiveIntegerField(_("km out"), null=True, blank=True, editable=False)
    km_in = models.PositiveIntegerField(_("km in"), null=True, blank=True, editable=False)
    status = models.CharField(
        _("status"), max_length=10, choices=Status.choices, default=Status.PLANNED, editable=False
    )
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=~Q(origin=models.F("destination")), name="vr_transfer_distinct")
        ]


class Downtime(VModel):
    """Period a vehicle cannot be rented (service, repair, accident, inspection), linked to the garage (RG18)."""

    class Kind(models.TextChoices):
        SERVICE = "service", _("Service")
        REPAIR = "repair", _("Repair")
        ACCIDENT = "accident", _("Accident")
        INSPECTION = "inspection", _("Technical inspection")
        OTHER = "other", _("Other")

    class Status(models.TextChoices):
        OPEN = "open", _("In progress")
        CLOSED = "closed", _("Closed")

    FINAL = ("closed",)
    vehicle = models.ForeignKey(FleetVehicle, on_delete=models.PROTECT, related_name="downtimes")
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.SERVICE)
    reason = models.CharField(_("reason"), max_length=200)
    starts_at = models.DateTimeField(_("from"))
    expected_end = models.DateField(_("expected back on"), null=True, blank=True)
    ended_at = models.DateTimeField(_("back at"), null=True, blank=True, editable=False)
    garage_order_ref = models.CharField(_("repair order"), max_length=60, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OPEN, editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        ordering = ["-starts_at"]


class Incident(VModel):
    """Accident, theft or breakdown during a rental or not: police report, insurer, excess (sinistre)."""

    class Kind(models.TextChoices):
        ACCIDENT = "accident", _("Accident")
        THEFT = "theft", _("Theft")
        BREAKDOWN = "breakdown", _("Breakdown")
        VANDALISM = "vandalism", _("Vandalism")

    class Status(models.TextChoices):
        DECLARED = "declared", _("Declared")
        WITH_INSURER = "insurer", _("With the insurer")
        CLOSED = "closed", _("Closed")

    FINAL = ("closed",)
    vehicle = models.ForeignKey(FleetVehicle, on_delete=models.PROTECT, related_name="incidents")
    agreement = models.ForeignKey(Agreement, null=True, blank=True, on_delete=models.PROTECT, related_name="incidents")
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.ACCIDENT)
    occurred_at = models.DateTimeField(_("occurred at"))
    place = models.CharField(_("place"), max_length=150, blank=True)
    description = models.TextField(_("description"))
    third_party = models.CharField(_("third party"), max_length=200, blank=True)
    police_report = models.CharField(_("police report"), max_length=60, blank=True)
    insurer_ref = models.CharField(_("insurer claim number"), max_length=60, blank=True)
    estimated_cost = money("estimated cost")
    insurer_paid = money("paid by the insurer")
    status = models.CharField(
        _("status"), max_length=10, choices=Status.choices, default=Status.DECLARED, editable=False
    )
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        ordering = ["-occurred_at"]
