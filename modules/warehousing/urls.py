"""API and generic screens of module 92 (/apps/warehousing), grouped by sub-domain."""

import functools

from omni.core.permissions import ensure_perm
from omni.vertical import VResource

from . import services as s
from .models import (
    BillingStatement,
    CountLine,
    CycleCount,
    Discrepancy,
    DiscrepancyReason,
    Item,
    Location,
    LocationType,
    Movement,
    Order,
    OrderLine,
    Parcel,
    PickTask,
    PutawayTask,
    Receipt,
    ReceiptLine,
    StockUnit,
    StorageAgreement,
    TariffLine,
    ValueAddedService,
    Wave,
    Zone,
)
from .workflows import (
    agreement_flow,
    count_flow,
    discrepancy_flow,
    order_flow,
    putaway_flow,
    receipt_flow,
    wave_flow,
)

M = "warehousing"
BASE = ["id", "entity_id"]
REF = ["code", "name", "order", "is_active"]
R = []


def guard(perm: str, fn):
    """Custom actions check their right like transitions do (the kit only checks transitions)."""

    @functools.wraps(fn)
    def run(obj, actor, data):
        ensure_perm(actor, f"{M}.{perm}", entity_id=obj.entity_id)
        return fn(obj, actor, data)

    return run


def res(model, slug, label, group, fields, writable=(), **kw):
    R.append(
        VResource(
            model=model,
            endpoint=f"{M}/{slug}",
            module=M,
            label=label,
            group=group,
            fields=[*BASE, *fields],
            writable=list(writable),
            **kw,
        )
    )


IN, STOCK, OUT, BILL, REFS = "Réceptions", "Stock", "Expéditions", "Contrats et facturation", "Référentiels"

# Inbound
RC = ["customer_id", "asn_reference", "expected_on", "dock_id", "carrier_reference", "truck_plate", "seal"]
res(
    Receipt,
    "receipts",
    "Réceptions (avis d'arrivée)",
    IN,
    ["number", *RC, "arrived_at", "received_on", "status", "status_reason"],
    RC,
    workflow=receipt_flow,
    numbering={"setting": "numbering.receipt_pattern", "name": "receipt"},
    ordering="expected_on",
    filters={"customer_id", "status", "expected_on", "number"},
)
RL = [
    "receipt_id",
    "item_id",
    "expected_quantity",
    "received_quantity",
    "damaged_quantity",
    "lot",
    "expiry_date",
    "sscc",
    "location_id",
]
res(ReceiptLine, "receipt-lines", "Lignes de réception", IN, RL, RL, filters={"receipt_id", "item_id"})
DS = ["receipt_id", "line_id", "kind", "quantity", "reason_id", "note"]
res(
    Discrepancy,
    "discrepancies",
    "Écarts de réception",
    IN,
    [*DS, "status", "status_reason"],
    DS,
    workflow=discrepancy_flow,
    filters={"receipt_id", "status", "kind"},
)
res(
    PutawayTask,
    "putaways",
    "Rangements",
    IN,
    ["unit_id", "receipt_id", "suggested_id", "location_id", "done_at", "status"],
    [],
    workflow=putaway_flow,
    filters={"status", "receipt_id"},
)

# Stock
res(
    StockUnit,
    "stock",
    "Stock par emplacement",
    STOCK,
    [
        "customer_id",
        "item_id",
        "location_id",
        "lot",
        "expiry_date",
        "sscc",
        "received_on",
        "quantity",
        "reserved",
        "hold",
        "hold_reason",
    ],
    [],
    filters={"customer_id", "item_id", "location_id", "lot", "hold"},
    actions={"relocate": s.relocate, "hold": s.hold_unit, "release": s.release_unit},
    action_perms=("move_stockunit",),
)
res(
    Movement,
    "movements",
    "Mouvements",
    STOCK,
    ["kind", "customer_id", "item_id", "quantity", "date", "from_location_id", "to_location_id", "lot", "reference"],
    [],
    filters={"customer_id", "item_id", "kind", "date"},
    ordering="-date",
)
CC = ["zone_id", "planned_on", "blind"]
res(
    CycleCount,
    "counts",
    "Inventaires tournants",
    STOCK,
    ["number", *CC, "status", "status_reason"],
    CC,
    workflow=count_flow,
    numbering={"setting": "numbering.count_pattern", "name": "count"},
    filters={"status", "zone_id"},
)
res(
    CountLine,
    "count-lines",
    "Lignes d'inventaire",
    STOCK,
    ["count_id", "unit_id", "location_id", "item_id", "lot", "expected_quantity", "counted_quantity", "reason_id"],
    ["counted_quantity", "reason_id"],
    validate=s.validate_count_line,
    filters={"count_id", "location_id"},
)
IT = [
    "customer_id",
    "sku",
    "description",
    "barcode",
    "units_per_pallet",
    "units_per_carton",
    "unit_weight_kg",
    "storage_condition",
    "tracks_expiry",
    "min_shelf_life_days",
]
res(
    Item,
    "items",
    "Articles clients",
    STOCK,
    IT,
    IT,
    validate=s.validate_item,
    filters={"customer_id", "sku", "barcode"},
    extra={"available": lambda i: str(s.available(i))},
)

# Outbound
WV = ["planned_on", "carrier"]
res(
    Wave,
    "waves",
    "Vagues de préparation",
    OUT,
    ["number", *WV, "status", "status_reason"],
    WV,
    workflow=wave_flow,
    numbering={"setting": "numbering.wave_pattern", "name": "wave"},
    filters={"status", "planned_on"},
    actions={"pick_list": s.pick_list},
)
OR = [
    "customer_id",
    "client_reference",
    "wave_id",
    "consignee",
    "address",
    "requested_on",
    "priority",
    "min_shelf_life_days",
    "carrier",
    "tracking_number",
]
res(
    Order,
    "orders",
    "Commandes de préparation",
    OUT,
    ["number", *OR, "shipped_on", "status", "status_reason"],
    OR,
    workflow=order_flow,
    numbering={"setting": "numbering.order_pattern", "name": "order"},
    filters={"customer_id", "status", "wave_id", "requested_on", "number"},
)
res(
    OrderLine,
    "order-lines",
    "Lignes de commande",
    OUT,
    ["order_id", "item_id", "quantity", "lot", "picked_quantity"],
    ["order_id", "item_id", "quantity", "lot"],
    validate=s.validate_order_line,
    filters={"order_id"},
)
res(
    PickTask,
    "picks",
    "Prélèvements",
    OUT,
    ["order_id", "line_id", "unit_id", "location_id", "quantity", "picked_quantity", "status"],
    [],
    filters={"order_id", "status", "location_id"},
    actions={"confirm": s.pick_task},
    action_perms=("pick_order",),
)
PC = ["order_id", "kind", "weight_kg", "contents"]
res(
    Parcel,
    "parcels",
    "Colis expédiés (SSCC)",
    OUT,
    [*PC, "sscc"],
    PC,
    validate=s.validate_parcel,
    filters={"order_id", "sscc"},
)

# Agreements and billing
AG = [
    "customer_id",
    "reference",
    "start_date",
    "end_date",
    "pallet_day_rate",
    "handling_in_rate",
    "handling_out_rate",
    "minimum_monthly",
    "liability_limit",
]
res(
    StorageAgreement,
    "agreements",
    "Contrats de stockage",
    BILL,
    [*AG, "billed_until", "status"],
    AG,
    workflow=agreement_flow,
    validate=s.validate_agreement,
    filters={"customer_id", "status"},
    actions={"bill": s.bill_period},
    action_perms=("bill_storageagreement",),
)
TL = ["agreement_id", "kind", "label", "rate", "quantity"]
res(
    TariffLine,
    "tariffs",
    "Grilles tarifaires",
    BILL,
    TL,
    TL,
    validate=s.validate_tariff,
    filters={"agreement_id", "kind"},
)
VS = ["agreement_id", "tariff_id", "date", "quantity", "order_id", "receipt_id", "note"]
res(
    ValueAddedService,
    "services",
    "Prestations annexes",
    BILL,
    VS,
    VS,
    validate=s.validate_service,
    filters={"agreement_id", "date"},
)
res(
    BillingStatement,
    "statements",
    "Relevés de facturation",
    BILL,
    [
        "agreement_id",
        "start",
        "end",
        "pallet_days",
        "units_in",
        "units_out",
        "orders",
        "pick_lines",
        "storage_amount",
        "handling_amount",
        "services_amount",
        "minimum_adjustment",
        "total",
        "invoice_id",
    ],
    [],
    filters={"agreement_id"},
    ordering="-end",
)

# References
LC = [
    "warehouse_id",
    "zone_id",
    "type_id",
    "code",
    "aisle",
    "rack",
    "level",
    "kind",
    "capacity_pallets",
    "max_weight_kg",
    "blocked",
]
res(
    Location,
    "locations",
    "Emplacements",
    REFS,
    [*LC, "last_counted_on"],
    LC,
    validate=s.validate_location,
    ordering="code",
    filters={"warehouse_id", "zone_id", "code", "blocked", "kind"},
    extra={"pallets": s.pallets_at},
)
res(
    Zone,
    "zones",
    "Zones",
    REFS,
    [*REF, "warehouse_id", "kind", "area_m2"],
    [*REF, "warehouse_id", "kind", "area_m2"],
    filters={"code", "warehouse_id", "kind"},
)
res(
    LocationType,
    "location-types",
    "Types d'emplacement",
    REFS,
    [*REF, "capacity_pallets", "max_weight_kg", "is_dock", "is_pick_face"],
    [*REF, "capacity_pallets", "max_weight_kg", "is_dock", "is_pick_face"],
    filters={"code"},
)
res(DiscrepancyReason, "reasons", "Motifs d'écart", REFS, REF, REF, filters={"code"})

urlpatterns = [u for r in R for u in r.urls()]

from . import dashboard  # noqa: E402,F401  (registers the indicators of /apps/warehousing)

# Work lists kept in the menu although they belong to a parent record.
from omni.vertical import show_in_menu  # noqa: E402

show_in_menu(M, "putaways", "picks", "discrepancies")

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("warehousing", "receipts", "orders", "stock", "waves")
