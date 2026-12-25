"""Freight forwarding and customs brokerage (module 65, v0.2): references (Incoterms 2020, customs regimes and their
documents, places UN/LOCODE, carriers and free-time tariffs, terminals, HS codes), quotations, shipment files with
documents, packages, containers (ISO 6346), haulage, customs declarations, charges, customer advances,
subcontracting, tracking and cargo claims. docs/06-classes.md."""

from __future__ import annotations

from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, currency, money, unique_code

INCOTERMS = [(c, c) for c in ("EXW", "FCA", "CPT", "CIP", "DAP", "DPU", "DDP", "FAS", "FOB", "CFR", "CIF")]
MODES = [("sea", _("Sea")), ("air", _("Air")), ("road", _("Road")), ("rail", _("Rail"))]
SIZES = [("20", "20'"), ("40", "40'")]

# ── SD01 References ───────────────────────────────────────────────────────────────────────────


class Incoterm(VReference):
    """Incoterms 2020 rule: who pays the main carriage and the insurance (RG09)."""

    seller_pays_freight = models.BooleanField(_("seller pays the main carriage"), default=False)
    seller_pays_insurance = models.BooleanField(_("seller pays the insurance"), default=False)
    sea_only = models.BooleanField(_("sea and inland waterway only"), default=False)
    risk_transfer = models.CharField(_("transfer of risk"), max_length=150, blank=True)

    class Meta(VReference.Meta):
        constraints = [unique_code("ff_incoterm")]


class DocumentType(VReference):
    """Kind of document of a file (bill of lading, air waybill, CMR, commercial invoice, certificate of origin…)."""

    class Meta(VReference.Meta):
        constraints = [unique_code("ff_documenttype")]


class CustomsRegime(VReference):
    """Customs regime (IM4, IM7, EX1, T1…) and the documents it requires before declaring (RG07)."""

    direction = models.CharField(
        _("direction"),
        max_length=7,
        default="import",
        choices=[("import", _("Import")), ("export", _("Export")), ("transit", _("Transit"))],
    )
    required_documents = models.ManyToManyField(
        DocumentType, blank=True, related_name="+", verbose_name=_("required documents")
    )

    class Meta(VReference.Meta):
        constraints = [unique_code("ff_customsregime")]


class Place(VReference):
    """Port, airport, border post or inland depot, identified by its UN/LOCODE."""

    unlocode = models.CharField(_("UN/LOCODE"), max_length=5, blank=True)
    country = models.CharField(_("country"), max_length=2, blank=True)
    kind = models.CharField(
        _("kind"),
        max_length=8,
        default="port",
        choices=[
            ("port", _("Seaport")),
            ("airport", _("Airport")),
            ("border", _("Border post")),
            ("depot", _("Inland depot")),
        ],
    )

    class Meta(VReference.Meta):
        constraints = [unique_code("ff_place")]


class Carrier(VReference):
    """Shipping line, airline or haulier."""

    mode = models.CharField(_("mode"), max_length=5, choices=MODES, default="sea")
    scac = models.CharField(_("SCAC / IATA code"), max_length=4, blank=True)

    class Meta(VReference.Meta):
        constraints = [unique_code("ff_carrier")]


class FreeTimeRule(VModel):
    """Free days and daily rates of a carrier by container size: demurrage (in the terminal) or detention (outside),
    with two tiers (RG04, RG12)."""

    carrier = models.ForeignKey(Carrier, on_delete=models.CASCADE, related_name="free_time")
    kind = models.CharField(
        _("kind"),
        max_length=10,
        default="demurrage",
        choices=[("demurrage", _("Demurrage")), ("detention", _("Detention"))],
    )
    size = models.CharField(_("size"), max_length=2, choices=SIZES, default="20")
    free_days = models.PositiveSmallIntegerField(_("free days"), default=10)
    rate = money("daily rate (first tier)")
    tier_days = models.PositiveSmallIntegerField(_("days of the first tier"), default=10)
    rate_after = money("daily rate after")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["carrier", "kind", "size"], name="ff_freetime_once")]

    def __str__(self) -> str:
        return f"{self.carrier} {self.get_kind_display()} {self.size}'"


class Terminal(VReference):
    """Port or airport terminal: storage (magasinage) free days and daily rate by size (RG11)."""

    place = models.ForeignKey(Place, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    storage_free_days = models.PositiveSmallIntegerField(_("storage free days"), default=7)
    storage_rate_20 = money("storage per day (20')")
    storage_rate_40 = money("storage per day (40')")

    class Meta(VReference.Meta):
        constraints = [unique_code("ff_terminal")]


class HsCode(VModel):
    """Tariff line of the Harmonized System (6 digits + national extension) with the country's rates (RG02)."""

    code = models.CharField(_("HS code"), max_length=10)
    description = models.CharField(_("description"), max_length=255)
    duty_rate = models.DecimalField(_("duty %"), max_digits=5, decimal_places=2, default=0)
    vat_rate = models.DecimalField(_("VAT %"), max_digits=5, decimal_places=2, default=0)
    other_taxes_rate = models.DecimalField(_("other taxes %"), max_digits=5, decimal_places=2, default=0)

    class Meta:
        ordering = ["code"]
        constraints = [unique_code("ff_hscode")]

    def __str__(self) -> str:
        return f"{self.code} {self.description}"


# ── SD02 Quotations ───────────────────────────────────────────────────────────────────────────


class Quotation(VModel):
    """Quotation (cotation) to a customer; accepted, it opens the file with estimated charges (RG10)."""

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        SENT = "sent", _("Sent")
        ACCEPTED = "accepted", _("Accepted")
        REFUSED = "refused", _("Refused")
        EXPIRED = "expired", _("Expired")

    FINAL = ("accepted", "refused", "expired")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    direction = models.CharField(
        _("direction"),
        max_length=7,
        default="import",
        choices=[("import", _("Import")), ("export", _("Export")), ("transit", _("Transit"))],
    )
    mode = models.CharField(_("mode"), max_length=5, choices=MODES, default="sea")
    incoterm = models.CharField(_("Incoterm 2020"), max_length=3, choices=INCOTERMS, default="FOB")
    origin = models.CharField(_("origin"), max_length=120)
    destination = models.CharField(_("destination"), max_length=120)
    goods_description = models.CharField(_("goods"), max_length=255, blank=True)
    valid_until = models.DateField(_("valid until"), null=True, blank=True, editable=False)
    total = money("total", editable=False)
    shipment = models.ForeignKey(
        "Shipment", null=True, blank=True, on_delete=models.SET_NULL, related_name="+", editable=False
    )
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT, editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    def __str__(self) -> str:
        return self.number or f"#{self.pk}"


class QuotationLine(VModel):
    class Kind(models.TextChoices):
        FREIGHT = "freight", _("Main carriage")
        INSURANCE = "insurance", _("Insurance")
        DISBURSEMENT = "disbursement", _("Disbursement (estimated)")
        SERVICE = "service", _("Service")

    quotation = models.ForeignKey(Quotation, on_delete=models.CASCADE, related_name="lines")
    kind = models.CharField(_("kind"), max_length=12, choices=Kind.choices, default=Kind.SERVICE)
    label = models.CharField(_("label"), max_length=150)
    cost = money("expected cost")
    amount = money("price")


# ── SD03 Files ────────────────────────────────────────────────────────────────────────────────


class Shipment(VModel):
    class Status(models.TextChoices):
        OPENED = "opened", _("Opened")
        DOCUMENTS = "documents", _("Documents received")
        DECLARED = "declared", _("Declared to customs")
        RELEASED = "released", _("Released (bon à enlever)")
        DELIVERED = "delivered", _("Delivered")
        CLOSED = "closed", _("Closed and invoiced")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("closed", "cancelled")
    number = models.CharField(_("file number"), max_length=40, blank=True, editable=False)
    customer = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    shipper = models.CharField(_("shipper"), max_length=150, blank=True)
    consignee = models.CharField(_("consignee"), max_length=150, blank=True)
    direction = models.CharField(
        _("direction"),
        max_length=7,
        default="import",
        choices=[("import", _("Import")), ("export", _("Export")), ("transit", _("Transit"))],
    )
    mode = models.CharField(_("mode"), max_length=5, default="sea", choices=MODES)
    incoterm = models.CharField(_("Incoterm 2020"), max_length=3, choices=INCOTERMS, default="CIF")
    regime = models.ForeignKey(
        CustomsRegime,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("customs regime"),
    )
    origin = models.CharField(_("origin (port / airport)"), max_length=120)
    destination = models.CharField(_("destination"), max_length=120)
    port_of_loading = models.ForeignKey(
        Place, null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name=_("port of loading")
    )
    port_of_discharge = models.ForeignKey(
        Place, null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name=_("port of discharge")
    )
    carrier_ref = models.ForeignKey(
        Carrier,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("shipping line / airline"),
    )
    terminal = models.ForeignKey(Terminal, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    transport_document = models.CharField(_("B/L, AWB or CMR"), max_length=60, blank=True)
    carrier = models.CharField(_("carrier, vessel or flight"), max_length=120, blank=True)
    eta = models.DateField(_("expected arrival"), null=True, blank=True)
    arrived_on = models.DateField(_("actual arrival"), null=True, blank=True)
    goods_description = models.TextField(_("goods"), blank=True)
    goods_value = money("goods value (customs)")
    currency = currency()
    exchange_rate = models.DecimalField(
        _("exchange rate to local currency"), max_digits=12, decimal_places=6, default=1
    )
    chargeable_weight = models.DecimalField(
        _("chargeable weight (kg)"), max_digits=12, decimal_places=2, default=0, editable=False
    )
    invoice = models.ForeignKey(
        "omni_sales.SalesDocument", null=True, blank=True, on_delete=models.PROTECT, related_name="+", editable=False
    )
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OPENED, editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["entity", "number"], condition=~Q(number=""), name="ff_shipment_number")
        ]

    def __str__(self) -> str:
        return self.number or f"#{self.pk}"


class ShipmentDocument(VModel):
    """Document of a file: expected, received, checked (RG07)."""

    class Status(models.TextChoices):
        EXPECTED = "expected", _("Expected")
        RECEIVED = "received", _("Received")
        CHECKED = "checked", _("Checked")

    shipment = models.ForeignKey(Shipment, on_delete=models.CASCADE, related_name="documents")
    doc_type = models.ForeignKey(
        DocumentType, on_delete=models.PROTECT, related_name="+", verbose_name=_("document type")
    )
    reference = models.CharField(_("reference"), max_length=60, blank=True)
    received_on = models.DateField(_("received on"), null=True, blank=True)
    state = models.CharField(_("state"), max_length=10, choices=Status.choices, default=Status.EXPECTED)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["shipment", "doc_type"], name="ff_document_once")]


class Package(VModel):
    """Packing line (pallets, cartons, crates) for chargeable weight (RG08)."""

    shipment = models.ForeignKey(Shipment, on_delete=models.CASCADE, related_name="packages")
    kind = models.CharField(
        _("kind"),
        max_length=10,
        default="pallet",
        choices=[
            ("pallet", _("Pallet")),
            ("carton", _("Carton")),
            ("crate", _("Crate")),
            ("bag", _("Bag")),
            ("other", _("Other")),
        ],
    )
    count = models.PositiveIntegerField(_("count"), default=1)
    gross_weight_kg = models.DecimalField(_("gross weight kg"), max_digits=10, decimal_places=2)
    volume_m3 = models.DecimalField(_("volume m³"), max_digits=10, decimal_places=3, default=0)
    marks = models.CharField(_("marks and numbers"), max_length=150, blank=True)


class Container(VModel):
    class Type(models.TextChoices):
        DV20 = "20DV", "20' dry"
        DV40 = "40DV", "40' dry"
        HC40 = "40HC", "40' high cube"
        RF20 = "20RF", "20' reefer"
        RF40 = "40RF", "40' reefer"
        OT40 = "40OT", "40' open top"

    shipment = models.ForeignKey(Shipment, on_delete=models.CASCADE, related_name="containers")
    number = models.CharField(_("container number (ISO 6346)"), max_length=11)
    type = models.CharField(_("type"), max_length=4, choices=Type.choices, default=Type.DV40)
    seal = models.CharField(_("seal"), max_length=30, blank=True)
    gross_weight_kg = models.DecimalField(_("gross weight kg"), max_digits=10, decimal_places=1, null=True, blank=True)
    free_days = models.PositiveSmallIntegerField(_("free days"), default=10)
    discharged_on = models.DateField(_("discharged on"), null=True, blank=True)
    gate_out_on = models.DateField(_("left the terminal on"), null=True, blank=True)
    returned_on = models.DateField(_("empty returned on"), null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["shipment", "number"], name="ff_container_unique")]

    def __str__(self) -> str:
        return self.number

    @property
    def size(self) -> str:
        return self.type[:2]


class Haulage(VModel):
    """Inland trucking of a container or goods from the port to the customer, with proof of delivery (RG15)."""

    class Status(models.TextChoices):
        PLANNED = "planned", _("Planned")
        ON_ROAD = "on_road", _("On the road")
        DELIVERED = "delivered", _("Delivered")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("delivered", "cancelled")
    shipment = models.ForeignKey(Shipment, on_delete=models.PROTECT, related_name="haulages")
    container = models.ForeignKey(Container, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    haulier = models.ForeignKey(
        "omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    truck_plate = models.CharField(_("truck"), max_length=20, blank=True)
    driver_name = models.CharField(_("driver"), max_length=120, blank=True)
    delivery_address = models.CharField(_("delivery address"), max_length=200)
    planned_on = models.DateField(_("planned on"))
    departed_at = models.DateTimeField(_("departed at"), null=True, blank=True, editable=False)
    delivered_at = models.DateTimeField(_("delivered at"), null=True, blank=True, editable=False)
    received_by = models.CharField(_("received by"), max_length=150, blank=True, editable=False)
    cost = money("cost")
    status = models.CharField(
        _("status"), max_length=10, choices=Status.choices, default=Status.PLANNED, editable=False
    )
    status_reason = models.TextField(blank=True, editable=False)


# ── SD04 Customs ──────────────────────────────────────────────────────────────────────────────


class Declaration(VModel):
    """Customs declaration; its lines carry the HS codes and the computed duties."""

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        LODGED = "lodged", _("Lodged")
        ASSESSED = "assessed", _("Assessed (liquidated)")
        PAID = "paid", _("Duties paid")

    FINAL = ("paid",)
    shipment = models.ForeignKey(Shipment, on_delete=models.PROTECT, related_name="declarations")
    regime = models.CharField(
        _("customs regime"),
        max_length=20,
        default="IM4",
        help_text=_("e.g. IM4 release for consumption, IM7 warehousing, EX1, T1 transit"),
    )
    customs_reference = models.CharField(_("customs reference"), max_length=40, blank=True)
    duties = money("duties", editable=False)
    taxes = money("VAT and taxes", editable=False)
    total = money("total to pay", editable=False)
    receipt = models.CharField(_("payment receipt"), max_length=40, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT, editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class DeclarationLine(VModel):
    declaration = models.ForeignKey(Declaration, on_delete=models.CASCADE, related_name="lines")
    hs = models.ForeignKey(
        HsCode, null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name=_("tariff line")
    )
    hs_code = models.CharField(_("HS code"), max_length=10)
    description = models.CharField(_("description"), max_length=255)
    origin_country = models.CharField(_("origin country"), max_length=2, blank=True)
    customs_value = money("customs value")
    duty_rate = models.DecimalField(_("duty %"), max_digits=5, decimal_places=2, default=0)
    vat_rate = models.DecimalField(_("VAT %"), max_digits=5, decimal_places=2, default=0)
    other_taxes_rate = models.DecimalField(_("other taxes %"), max_digits=5, decimal_places=2, default=0)


# ── SD05 Money: charges, advances, subcontracting ────────────────────────────────────────────


class Charge(VModel):
    """Disbursement (paid on the customer's behalf, re-billed at cost, no tax) or service (taxed)."""

    shipment = models.ForeignKey(Shipment, on_delete=models.PROTECT, related_name="charges")
    kind = models.CharField(
        _("kind"), max_length=12, choices=[("disbursement", _("Disbursement")), ("service", _("Service"))]
    )
    label = models.CharField(_("label"), max_length=150)
    amount = money("amount")
    cost = money("our cost")
    estimated = models.BooleanField(_("estimate (from the quotation)"), default=False)
    receipt = models.CharField(_("supporting receipt"), max_length=60, blank=True)
    supplier = models.ForeignKey(
        "omni_contacts.Contact", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )


class Advance(VModel):
    """Funds received from the customer before paying duties and disbursements (provision) (RG13)."""

    shipment = models.ForeignKey(Shipment, on_delete=models.PROTECT, related_name="advances")
    received_on = models.DateField(_("received on"))
    amount = money("amount")
    method = models.CharField(
        _("method"),
        max_length=10,
        default="transfer",
        choices=[
            ("transfer", _("Transfer")),
            ("cash", _("Cash")),
            ("cheque", _("Cheque")),
            ("mobile", _("Mobile money")),
        ],
    )
    reference = models.CharField(_("reference"), max_length=60, blank=True)


class Subcontract(VModel):
    """Service bought from a subcontractor (handling, trucking, storage, fumigation…) for a file (RG14)."""

    class Status(models.TextChoices):
        ORDERED = "ordered", _("Ordered")
        DONE = "done", _("Done")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("done", "cancelled")
    shipment = models.ForeignKey(Shipment, on_delete=models.PROTECT, related_name="subcontracts")
    supplier = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    service = models.CharField(_("service"), max_length=150)
    cost = money("cost")
    resale_price = money("price to the customer")
    rebill_as = models.CharField(
        _("re-billed as"),
        max_length=12,
        default="service",
        choices=[("service", _("Service")), ("disbursement", _("Disbursement"))],
    )
    supplier_invoice = models.CharField(_("supplier invoice"), max_length=60, blank=True)
    status = models.CharField(
        _("status"), max_length=10, choices=Status.choices, default=Status.ORDERED, editable=False
    )
    status_reason = models.TextField(blank=True, editable=False)


# ── SD06 Tracking and claims ──────────────────────────────────────────────────────────────────


class TrackingEvent(VModel):
    shipment = models.ForeignKey(Shipment, on_delete=models.CASCADE, related_name="events")
    date = models.DateTimeField(_("date"))
    location = models.CharField(_("location"), max_length=120, blank=True)
    code = models.CharField(_("event"), max_length=30)
    note = models.CharField(_("note"), max_length=255, blank=True)
    visible_to_customer = models.BooleanField(_("visible to the customer"), default=True)

    class Meta:
        ordering = ["shipment", "date"]


class CargoClaim(VModel):
    """Damage, shortage or delay found at delivery, claimed against the carrier or the insurer (RG16)."""

    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        FILED = "filed", _("Filed")
        SETTLED = "settled", _("Settled")
        REJECTED = "rejected", _("Rejected")

    FINAL = ("settled", "rejected")
    shipment = models.ForeignKey(Shipment, on_delete=models.PROTECT, related_name="claims")
    kind = models.CharField(
        _("kind"),
        max_length=10,
        default="damage",
        choices=[("damage", _("Damage")), ("shortage", _("Shortage")), ("delay", _("Delay"))],
    )
    against = models.CharField(
        _("against"),
        max_length=10,
        default="carrier",
        choices=[
            ("carrier", _("Carrier")),
            ("insurer", _("Insurer")),
            ("terminal", _("Terminal")),
            ("haulier", _("Haulier")),
        ],
    )
    found_on = models.DateField(_("found on"))
    description = models.TextField(_("description"))
    amount_claimed = money("amount claimed")
    amount_settled = money("amount settled", editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OPEN, editable=False)
    status_reason = models.TextField(blank=True, editable=False)
