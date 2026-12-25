"""Property rental (module 48) v0.2: properties and equipment, owner mandates, leases and guarantees,
rent calls, tenant payments and allocation, reminders, inspections compared item by item, incidents,
recoverable charges and their yearly settlement, rent revisions, deposit deductions, owner statements."""

from __future__ import annotations

from decimal import Decimal

from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, currency, money, unique_code

ZERO = Decimal("0")


# ── SD01 Reference data ───────────────────────────────────────────────────────────────────────


class PropertyType(VReference):
    """Kind of property (T1): apartment, house, shop, office, land, room."""

    is_residential = models.BooleanField(_("residential"), default=True)

    class Meta(VReference.Meta):
        constraints = [unique_code("rental_propertytype")]


class ChargeType(VReference):
    """Kind of building expense (water, electricity of common areas, caretaker, insurance, tax…)."""

    recoverable = models.BooleanField(_("recoverable from the tenant"), default=True)

    class Meta(VReference.Meta):
        constraints = [unique_code("rental_chargetype")]


class ReminderLevel(VReference):
    """Graduated reminder for unpaid rent (RG10): friendly letter, formal notice, litigation."""

    days_late = models.PositiveSmallIntegerField(_("days late"), default=5)
    fee = money("reminder fee")
    message = models.TextField(_("message"), blank=True)

    class Meta(VReference.Meta):
        constraints = [unique_code("rental_reminderlevel")]


class IndexSeries(VReference):
    """Rent revision index (national rent index, construction cost index…): values are typed in by the client."""

    class Meta(VReference.Meta):
        verbose_name, verbose_name_plural = _("index series"), _("index series")
        constraints = [unique_code("rental_indexseries")]


class IndexValue(VModel):
    series = models.ForeignKey(IndexSeries, on_delete=models.PROTECT, related_name="values")
    period = models.DateField(_("period (first day)"))
    value = models.DecimalField(_("value"), max_digits=10, decimal_places=3)

    class Meta:
        ordering = ["-period"]
        constraints = [models.UniqueConstraint(fields=["series", "period"], name="rental_one_index_value")]

    def __str__(self) -> str:
        return f"{self.series.code} {self.period:%m/%Y} = {self.value}"


# ── SD02 Properties, equipment, owner mandates ────────────────────────────────────────────────


class ManagementMandate(VModel):
    """Owner → manager management mandate (RG12): fees on what is collected, monthly payout."""

    class Basis(models.TextChoices):
        RENT = "rent", _("Rent collected")
        RENT_CHARGES = "rent_charges", _("Rent and charges collected")

    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    owner = models.ForeignKey(
        "omni_contacts.Contact", on_delete=models.PROTECT, related_name="+", verbose_name=_("owner")
    )
    start_date = models.DateField(_("start"))
    end_date = models.DateField(_("end"), null=True, blank=True)
    fee_rate = models.DecimalField(_("fee %"), max_digits=5, decimal_places=2, default=Decimal("10"))
    fee_basis = models.CharField(_("fee basis"), max_length=12, choices=Basis.choices, default=Basis.RENT)
    payout_day = models.PositiveSmallIntegerField(_("payout day"), default=10)
    bank_account = models.CharField(_("owner bank account"), max_length=60, blank=True)
    origin = models.CharField(_("origin"), max_length=80, blank=True, help_text=_("agency mandate (module 61)"))
    state = models.CharField(
        _("state"),
        max_length=10,
        default="active",
        choices=[("active", _("Active")), ("ended", _("Ended"))],
    )

    class Meta:
        verbose_name, verbose_name_plural = _("management mandate"), _("management mandates")
        ordering = ["-start_date"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "number"], condition=~Q(number=""), name="uniq_rental_mandate"),
        ]

    def __str__(self) -> str:
        return f"{self.number or self.pk} {self.owner}"


class Property(VModel):
    """A building or a lettable unit inside it (parent → units)."""

    class Status(models.TextChoices):
        AVAILABLE = "available", _("Available")
        LET = "let", _("Let")
        UNAVAILABLE = "unavailable", _("Unavailable (works…)")

    code = models.CharField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=150)
    type = models.ForeignKey(PropertyType, on_delete=models.PROTECT, related_name="properties", verbose_name=_("type"))
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="units", verbose_name=_("building")
    )
    owner = models.ForeignKey(
        "omni_contacts.Contact",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("owner (landlord)"),
    )
    mandate = models.ForeignKey(
        ManagementMandate,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="properties",
        verbose_name=_("management mandate"),
    )
    address = models.CharField(_("address"), max_length=255, blank=True)
    city = models.CharField(_("city"), max_length=120, blank=True)
    floor = models.CharField(_("floor"), max_length=10, blank=True)
    land_title = models.CharField(_("land title / cadastre"), max_length=60, blank=True)
    surface = models.DecimalField(_("surface m²"), max_digits=10, decimal_places=2, null=True, blank=True)
    rooms = models.PositiveSmallIntegerField(_("rooms"), null=True, blank=True)
    furnished = models.BooleanField(_("furnished"), default=False)
    water_meter = models.CharField(_("water meter"), max_length=40, blank=True)
    power_meter = models.CharField(_("electricity meter"), max_length=40, blank=True)
    reference_rent = money("reference rent")
    reference_charges = money("reference charges")
    status = models.CharField(
        _("status"), max_length=12, choices=Status.choices, default=Status.AVAILABLE, editable=False
    )

    class Meta:
        verbose_name, verbose_name_plural = _("property"), _("properties")
        ordering = ["code"]
        constraints = [unique_code("rental_property")]

    def __str__(self) -> str:
        return f"{self.code} {self.name}"


class Equipment(VModel):
    """Equipment of a property (water heater, air conditioner, pump…), with its warranty (RG15)."""

    property = models.ForeignKey(Property, on_delete=models.PROTECT, related_name="equipment")
    name = models.CharField(_("name"), max_length=120)
    brand = models.CharField(_("brand / model"), max_length=120, blank=True)
    serial = models.CharField(_("serial number"), max_length=60, blank=True)
    installed_on = models.DateField(_("installed on"), null=True, blank=True)
    warranty_until = models.DateField(_("warranty until"), null=True, blank=True)
    condition = models.CharField(
        _("condition"),
        max_length=6,
        default="good",
        choices=[("good", _("Good")), ("fair", _("Fair")), ("poor", _("Poor")), ("out", _("Out of order"))],
    )

    class Meta:
        verbose_name, verbose_name_plural = _("equipment"), _("equipment")
        ordering = ["property", "name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.property.code})"


# ── SD03 Leases ───────────────────────────────────────────────────────────────────────────────


class Lease(VModel):
    class Periodicity(models.TextChoices):
        MONTHLY = "monthly", _("Monthly")
        QUARTERLY = "quarterly", _("Quarterly")
        YEARLY = "yearly", _("Yearly")

    class Kind(models.TextChoices):
        RESIDENTIAL = "residential", _("Residential")
        COMMERCIAL = "commercial", _("Commercial / professional")

    class ChargesMode(models.TextChoices):
        PROVISION = "provision", _("Provision settled yearly")
        FLAT = "flat", _("Flat fee (no settlement)")

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        ACTIVE = "active", _("Active")
        NOTICE = "notice", _("Notice given")
        ENDED = "ended", _("Ended")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("ended", "cancelled")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    kind = models.CharField(_("kind"), max_length=12, choices=Kind.choices, default=Kind.RESIDENTIAL)
    property = models.ForeignKey(Property, on_delete=models.PROTECT, related_name="leases", verbose_name=_("property"))
    tenant = models.ForeignKey(
        "omni_contacts.Contact", on_delete=models.PROTECT, related_name="+", verbose_name=_("tenant")
    )
    guarantor = models.ForeignKey(
        "omni_contacts.Contact",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("guarantor"),
    )
    contract = models.ForeignKey(
        "omni_contracts.Contract",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("contract (module 76)"),
    )
    start_date = models.DateField(_("start"))
    end_date = models.DateField(_("end"), null=True, blank=True)
    periodicity = models.CharField(
        _("periodicity"), max_length=10, choices=Periodicity.choices, default=Periodicity.MONTHLY
    )
    payment_day = models.PositiveSmallIntegerField(_("payment day"), default=5)
    rent = money("rent")
    charges = money("charges")
    charges_mode = models.CharField(
        _("charges"), max_length=10, choices=ChargesMode.choices, default=ChargesMode.PROVISION
    )
    currency = currency()
    deposit = money("security deposit")
    deposit_received = money("deposit received", editable=False)
    index_series = models.ForeignKey(
        IndexSeries,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="leases",
        verbose_name=_("revision index"),
    )
    index_base = models.DecimalField(_("base index value"), max_digits=10, decimal_places=3, null=True, blank=True)
    indexation_rate = models.DecimalField(
        _("yearly indexation %"), max_digits=5, decimal_places=2, default=Decimal("0")
    )
    last_indexed_on = models.DateField(_("last indexation"), null=True, blank=True, editable=False)
    notice_months = models.PositiveSmallIntegerField(_("notice (months)"), default=3)
    notice_date = models.DateField(_("notice given on"), null=True, blank=True, editable=False)
    deposit_refunded = money("deposit refunded", editable=False)
    deposit_deductions = money("deposit deductions", editable=False)
    deposit_refunded_on = models.DateField(_("deposit refunded on"), null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT, editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)
    activated_at = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        verbose_name, verbose_name_plural = _("lease"), _("leases")
        ordering = ["-start_date"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "number"], condition=~Q(number=""), name="uniq_rental_lease"),
            models.UniqueConstraint(
                fields=["property"],
                condition=Q(status__in=["active", "notice"]),
                name="rental_one_running_lease_per_property",
            ),
            models.CheckConstraint(
                condition=Q(end_date__isnull=True) | Q(end_date__gt=models.F("start_date")), name="rental_lease_dates"
            ),
            models.CheckConstraint(condition=Q(payment_day__gte=1, payment_day__lte=28), name="rental_payment_day"),
        ]

    def __str__(self) -> str:
        return self.number or f"#{self.pk}"


class Guarantee(VModel):
    """Guarantee of a lease (RG14): personal guarantor, bank guarantee or insurance."""

    class Kind(models.TextChoices):
        PERSON = "person", _("Personal guarantor")
        BANK = "bank", _("Bank guarantee")
        INSURANCE = "insurance", _("Rent insurance")

    lease = models.ForeignKey(Lease, on_delete=models.CASCADE, related_name="guarantees")
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.PERSON)
    guarantor = models.ForeignKey(
        "omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    reference = models.CharField(_("reference"), max_length=60, blank=True)
    amount = money("amount covered")
    valid_until = models.DateField(_("valid until"), null=True, blank=True)

    class Meta:
        verbose_name, verbose_name_plural = _("guarantee"), _("guarantees")


class RentRevision(VModel):
    """History of rent revisions (RG06): by index or by fixed rate."""

    lease = models.ForeignKey(Lease, on_delete=models.CASCADE, related_name="revisions")
    effective_on = models.DateField(_("effective on"))
    old_rent = money("old rent")
    new_rent = money("new rent")
    index_old = models.DecimalField(_("old index"), max_digits=10, decimal_places=3, null=True, blank=True)
    index_new = models.DecimalField(_("new index"), max_digits=10, decimal_places=3, null=True, blank=True)
    capped = models.BooleanField(_("capped (P09)"), default=False)

    class Meta:
        verbose_name, verbose_name_plural = _("rent revision"), _("rent revisions")
        ordering = ["-effective_on"]


# ── SD04 Rent calls, payments, reminders ──────────────────────────────────────────────────────


class RentCall(VModel):
    """Rent call for one period; paid in full it gives a receipt (quittance)."""

    class Kind(models.TextChoices):
        RENT = "rent", _("Rent")
        SETTLEMENT = "settlement", _("Charges settlement")
        DEPOSIT = "deposit", _("Security deposit")
        FEE = "fee", _("Fee (reminder, repair)")

    class Status(models.TextChoices):
        DUE = "due", _("Due")
        PARTIAL = "partial", _("Partially paid")
        PAID = "paid", _("Paid")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("paid", "cancelled")
    lease = models.ForeignKey(Lease, on_delete=models.PROTECT, related_name="rent_calls")
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.RENT)
    label = models.CharField(_("label"), max_length=150, blank=True)
    period_start = models.DateField(_("period start"))
    period_end = models.DateField(_("period end"))
    due_date = models.DateField(_("due date"))
    rent = money("rent")
    charges = money("charges")
    total = money("total")
    amount_paid = money("amount paid", editable=False)
    invoice = models.ForeignKey(
        "omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT, related_name="+", editable=False
    )
    receipt_number = models.CharField(_("receipt number"), max_length=40, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DUE, editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)
    reminders_sent = models.PositiveSmallIntegerField(default=0, editable=False)

    class Meta:
        verbose_name, verbose_name_plural = _("rent call"), _("rent calls")
        ordering = ["-period_start"]
        constraints = [
            models.UniqueConstraint(
                fields=["lease", "period_start"], condition=Q(kind="rent"), name="rental_one_call_per_period"
            )
        ]
        indexes = [models.Index(fields=["entity", "status", "due_date"])]

    def __str__(self) -> str:
        return f"{self.lease} {self.period_start:%m/%Y} {self.get_kind_display()}"

    @property
    def balance(self) -> Decimal:
        return self.total - self.amount_paid


class TenantPayment(VModel):
    """Money received from a tenant (RG05): allocated to the oldest open calls, the rest stays as credit."""

    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    lease = models.ForeignKey(Lease, on_delete=models.PROTECT, related_name="payments")
    date = models.DateField(_("date"))
    amount = money("amount")
    method = models.CharField(
        _("method"),
        max_length=12,
        default="cash",
        choices=[
            ("cash", _("Cash")),
            ("transfer", _("Bank transfer")),
            ("cheque", _("Cheque")),
            ("mobile", _("Mobile money")),
            ("credit", _("Credit (charges settlement)")),
        ],
    )
    reference = models.CharField(_("reference"), max_length=60, blank=True)
    allocated = money("allocated", editable=False)

    class Meta:
        verbose_name, verbose_name_plural = _("tenant payment"), _("tenant payments")
        ordering = ["-date"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "number"], condition=~Q(number=""), name="uniq_rental_payment")
        ]

    def __str__(self) -> str:
        return self.number or f"#{self.pk}"

    @property
    def unallocated(self) -> Decimal:
        return self.amount - self.allocated


class Allocation(VModel):
    """Part of a payment matched to a rent call (lettrage)."""

    payment = models.ForeignKey(TenantPayment, on_delete=models.CASCADE, related_name="allocations")
    call = models.ForeignKey(RentCall, on_delete=models.PROTECT, related_name="allocations")
    amount = money("amount")

    class Meta:
        verbose_name, verbose_name_plural = _("allocation"), _("allocations")


class Reminder(VModel):
    """A reminder sent for an unpaid call (RG10), one per level."""

    call = models.ForeignKey(RentCall, on_delete=models.CASCADE, related_name="reminders")
    level = models.ForeignKey(ReminderLevel, on_delete=models.PROTECT, related_name="+")
    sent_on = models.DateField(_("sent on"))
    balance = money("balance at the time")
    fee_call = models.ForeignKey(RentCall, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        verbose_name, verbose_name_plural = _("reminder"), _("reminders")
        ordering = ["-sent_on"]
        constraints = [models.UniqueConstraint(fields=["call", "level"], name="rental_one_reminder_per_level")]


# ── SD05 Inspections ──────────────────────────────────────────────────────────────────────────


class Inspection(VModel):
    """Check-in or check-out inspection (état des lieux)."""

    class Kind(models.TextChoices):
        ENTRY = "entry", _("Check-in")
        EXIT = "exit", _("Check-out")

    lease = models.ForeignKey(Lease, on_delete=models.PROTECT, related_name="inspections")
    kind = models.CharField(_("kind"), max_length=6, choices=Kind.choices)
    date = models.DateField(_("date"))
    rooms = models.JSONField(
        _("rooms"), default=list, blank=True, help_text='[{"room": "Salon", "state": "good|fair|poor", "notes": ""}]'
    )
    meters = models.JSONField(_("meter readings"), default=dict, blank=True)
    keys = models.PositiveSmallIntegerField(_("keys handed"), default=0)
    signed_by_tenant = models.BooleanField(_("signed by the tenant"), default=False)
    notes = models.TextField(_("notes"), blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["lease", "kind"], name="rental_one_inspection_per_kind")]

    def __str__(self) -> str:
        return f"{self.get_kind_display()} {self.lease}"


STATES = {"new": 4, "good": 3, "fair": 2, "poor": 1, "missing": 0}


class InspectionItem(VModel):
    """One element of an inspection (room × element), compared between check-in and check-out (RG09)."""

    inspection = models.ForeignKey(Inspection, on_delete=models.CASCADE, related_name="items")
    room = models.CharField(_("room"), max_length=60)
    element = models.CharField(_("element"), max_length=80)
    state = models.CharField(
        _("state"),
        max_length=8,
        default="good",
        choices=[
            ("new", _("New")),
            ("good", _("Good")),
            ("fair", _("Fair")),
            ("poor", _("Poor")),
            ("missing", _("Missing")),
        ],
    )
    notes = models.CharField(_("notes"), max_length=255, blank=True)
    photo = models.CharField(_("photo (link)"), max_length=255, blank=True)

    class Meta:
        verbose_name, verbose_name_plural = _("inspection item"), _("inspection items")
        ordering = ["room", "element"]
        constraints = [
            models.UniqueConstraint(fields=["inspection", "room", "element"], name="rental_one_item_per_element")
        ]


# ── SD06 Incidents, charges and their settlement ──────────────────────────────────────────────


class Incident(VModel):
    """Repair or complaint about a property."""

    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        IN_PROGRESS = "in_progress", _("In progress")
        DONE = "done", _("Done")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("done", "cancelled")
    property = models.ForeignKey(Property, on_delete=models.PROTECT, related_name="incidents")
    lease = models.ForeignKey(Lease, null=True, blank=True, on_delete=models.PROTECT, related_name="incidents")
    equipment = models.ForeignKey(Equipment, null=True, blank=True, on_delete=models.PROTECT, related_name="incidents")
    title = models.CharField(_("title"), max_length=200)
    description = models.TextField(_("description"), blank=True)
    urgency = models.CharField(
        _("urgency"),
        max_length=6,
        default="normal",
        choices=[("low", _("Low")), ("normal", _("Normal")), ("high", _("Urgent"))],
    )
    supplier = models.ForeignKey(
        "omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    under_warranty = models.BooleanField(_("under warranty"), default=False, editable=False)
    charged_to = models.CharField(
        _("charged to"), max_length=10, default="owner", choices=[("owner", _("Owner")), ("tenant", _("Tenant"))]
    )
    cost = money("cost")
    done_on = models.DateField(_("done on"), null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=12, choices=Status.choices, default=Status.OPEN, editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)

    def __str__(self) -> str:
        return self.title


class ChargeExpense(VModel):
    """A building or unit expense (RG11): recoverable ones are shared among the tenants at settlement."""

    property = models.ForeignKey(
        Property, on_delete=models.PROTECT, related_name="expenses", help_text=_("the building or the unit")
    )
    type = models.ForeignKey(ChargeType, on_delete=models.PROTECT, related_name="expenses")
    date = models.DateField(_("date"))
    label = models.CharField(_("label"), max_length=150, blank=True)
    amount = money("amount")
    supplier = models.ForeignKey(
        "omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    statement = models.ForeignKey(
        "OwnerStatement", null=True, blank=True, on_delete=models.SET_NULL, related_name="+", editable=False
    )

    class Meta:
        verbose_name, verbose_name_plural = _("charge expense"), _("charge expenses")
        ordering = ["-date"]


class ChargeSettlement(VModel):
    """Yearly settlement of recoverable charges of one lease (RG11)."""

    lease = models.ForeignKey(Lease, on_delete=models.PROTECT, related_name="settlements")
    year = models.PositiveSmallIntegerField(_("year"))
    provisions = money("provisions called")
    actual = money("actual recoverable charges")
    balance = money("balance (+ due by the tenant)")
    detail = models.JSONField(_("detail"), default=list, blank=True)
    call = models.ForeignKey(RentCall, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    state = models.CharField(
        _("state"),
        max_length=10,
        default="draft",
        choices=[("draft", _("Draft")), ("issued", _("Issued"))],
    )

    class Meta:
        verbose_name, verbose_name_plural = _("charge settlement"), _("charge settlements")
        ordering = ["-year"]
        constraints = [models.UniqueConstraint(fields=["lease", "year"], name="rental_one_settlement_per_year")]


# ── SD07 Deposit, owner statements ────────────────────────────────────────────────────────────


class DepositDeduction(VModel):
    """A motivated deduction from the security deposit (RG08), usually from the inspection comparison."""

    lease = models.ForeignKey(Lease, on_delete=models.CASCADE, related_name="deductions")
    reason = models.CharField(_("reason"), max_length=200)
    amount = money("amount")
    item = models.ForeignKey(InspectionItem, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    evidence = models.CharField(_("evidence (quote, invoice, photo)"), max_length=255, blank=True)

    class Meta:
        verbose_name, verbose_name_plural = _("deposit deduction"), _("deposit deductions")


class OwnerStatement(VModel):
    """Monthly statement of a mandate (RG13): collected − fees − owner expenses = net paid to the owner."""

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        VALIDATED = "validated", _("Validated")
        PAID = "paid", _("Paid to the owner")

    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    mandate = models.ForeignKey(ManagementMandate, on_delete=models.PROTECT, related_name="statements")
    period_start = models.DateField(_("period start"))
    period_end = models.DateField(_("period end"))
    collected = money("collected", editable=False)
    fees = money("management fees", editable=False)
    expenses = money("owner expenses", editable=False)
    net = money("net to pay", editable=False)
    paid_on = models.DateField(_("paid on"), null=True, blank=True, editable=False)
    payment_reference = models.CharField(_("payment reference"), max_length=60, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT, editable=False)

    class Meta:
        verbose_name, verbose_name_plural = _("owner statement"), _("owner statements")
        ordering = ["-period_start"]
        constraints = [
            models.UniqueConstraint(fields=["mandate", "period_start"], name="rental_one_statement_per_period"),
            models.UniqueConstraint(fields=["entity", "number"], condition=~Q(number=""), name="uniq_rental_statement"),
        ]

    def __str__(self) -> str:
        return self.number or f"{self.mandate} {self.period_start:%m/%Y}"


class OwnerStatementLine(VModel):
    statement = models.ForeignKey(OwnerStatement, on_delete=models.CASCADE, related_name="lines")
    kind = models.CharField(
        _("kind"),
        max_length=8,
        choices=[("income", _("Rent collected")), ("fee", _("Fee")), ("expense", _("Expense"))],
    )
    label = models.CharField(_("label"), max_length=200)
    amount = money("amount (+ to the owner)")
    property = models.ForeignKey(Property, null=True, blank=True, on_delete=models.PROTECT, related_name="+")

    class Meta:
        verbose_name, verbose_name_plural = _("statement line"), _("statement lines")
