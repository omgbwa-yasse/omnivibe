"""API and generic screens of module 93 (/apps/courier), grouped by sub-domain."""

from omni.vertical import VResource

from . import services as s
from .models import (
    CashRemittance,
    Courier,
    CourierDocument,
    CourierOrder,
    CourierPayout,
    Incident,
    IncidentType,
    Merchant,
    MerchantPayout,
    OrderEvent,
    Rating,
    Route,
    ServiceLevel,
    Stop,
    TrackPoint,
    Zone,
    ZoneFare,
)
from .workflows import (
    courier_flow,
    courier_payout_flow,
    incident_flow,
    merchant_payout_flow,
    order_flow,
    remittance_flow,
    route_flow,
)

M = "courier"
BASE = ["id", "entity_id"]
REF = ["code", "name", "order", "is_active"]
R = []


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


ORD, TEAM, MONEY, REFS = "Courses", "Livreurs", "Espèces et paiements", "Référentiels"

# Orders
OR = [
    "customer_id",
    "merchant_id",
    "service_level_id",
    "route_id",
    "pickup_address",
    "pickup_lat",
    "pickup_lng",
    "dropoff_address",
    "dropoff_lat",
    "dropoff_lng",
    "recipient_name",
    "recipient_phone",
    "description",
    "weight_kg",
    "scheduled_for",
    "cod_amount",
]
res(
    CourierOrder,
    "orders",
    "Courses",
    ORD,
    [
        "number",
        *OR,
        "sequence",
        "pickup_zone_id",
        "dropoff_zone_id",
        "distance_km",
        "price",
        "courier_id",
        "assigned_at",
        "picked_at",
        "delivered_at",
        "delivered_to",
        "late",
        "payment_number",
        "cod_remitted",
        "status",
        "status_reason",
    ],
    OR,
    workflow=order_flow,
    validate=s.validate_order,
    numbering={"setting": "numbering.order_pattern", "name": "order"},
    filters={"status", "courier_id", "customer_id", "merchant_id", "route_id", "number", "late"},
    actions={"live": s.live},
)
ST = ["order_id", "sequence", "kind", "address", "lat", "lng", "contact_name", "contact_phone", "cod_amount"]
res(
    Stop,
    "stops",
    "Arrêts",
    ORD,
    [*ST, "done_at", "state"],
    ST,
    validate=s.validate_stop,
    filters={"order_id", "state"},
    actions={"complete": s.complete_stop},
    action_perms=("deliver_order",),
)
RT = ["courier_id", "date", "zone_id"]
res(
    Route,
    "routes",
    "Tournées",
    ORD,
    ["number", *RT, "distance_km", "status", "status_reason"],
    RT,
    workflow=route_flow,
    numbering={"setting": "numbering.route_pattern", "name": "route"},
    ordering="-date",
    filters={"courier_id", "date", "status"},
    actions={"plan": s.plan_action},
    action_perms=("dispatch_order",),
)
res(
    OrderEvent,
    "events",
    "Historique des courses",
    ORD,
    ["order_id", "code", "at", "lat", "lng", "note"],
    [],
    ordering="-at",
    filters={"order_id", "code"},
)
IN = ["order_id", "type_id", "at", "note"]
res(
    Incident,
    "incidents",
    "Incidents",
    ORD,
    [*IN, "resolution", "status", "status_reason"],
    IN,
    workflow=incident_flow,
    validate=s.validate_incident,
    filters={"order_id", "status", "type_id"},
)
res(
    Rating,
    "ratings",
    "Notes des clients",
    ORD,
    ["order_id", "score", "comment"],
    ["order_id", "score", "comment"],
    validate=s.validate_rating,
    filters={"order_id", "score"},
)

# Couriers
CO = ["user_id", "name", "phone", "vehicle", "plate", "home_zone_id", "employment", "commission_rate", "cash_limit"]
res(
    Courier,
    "couriers",
    "Livreurs",
    TEAM,
    [*CO, "status", "lat", "lng", "seen_at"],
    CO,
    workflow=courier_flow,
    filters={"status", "vehicle", "home_zone_id"},
    actions={"ping": s.ping, "remit": s.remit},
    action_perms=("settle_courier",),
    extra={"cash_held": lambda c: str(s.cash_held(c))},
)
CD = ["courier_id", "kind", "number", "expires_on"]
res(CourierDocument, "documents", "Documents des livreurs", TEAM, CD, CD, filters={"courier_id", "kind", "expires_on"})
res(
    TrackPoint,
    "track",
    "Positions",
    TEAM,
    ["courier_id", "order_id", "lat", "lng", "at"],
    [],
    ordering="-at",
    filters={"courier_id", "order_id"},
)

# Money
res(
    CashRemittance,
    "remittances",
    "Remises d'espèces",
    MONEY,
    ["courier_id", "date", "expected", "received", "difference", "status", "status_reason"],
    [],
    workflow=remittance_flow,
    ordering="-date",
    filters={"courier_id", "status", "date"},
)
PY = ["courier_id", "start", "end"]
res(
    CourierPayout,
    "courier-payouts",
    "Rémunération des livreurs",
    MONEY,
    [*PY, "deliveries", "amount", "reference", "status"],
    PY,
    workflow=courier_payout_flow,
    validate=s.validate_courier_payout,
    filters={"courier_id", "status"},
)
MP = ["merchant_id", "start", "end"]
res(
    MerchantPayout,
    "merchant-payouts",
    "Reversements aux marchands",
    MONEY,
    [*MP, "order_count", "cod_collected", "delivery_fees", "cod_fees", "net", "reference", "status"],
    MP,
    workflow=merchant_payout_flow,
    validate=s.validate_merchant_payout,
    filters={"merchant_id", "status"},
)
MC = ["contact_id", "billing", "cod_fee_rate", "payout_phone", "is_active"]
res(Merchant, "merchants", "Marchands", MONEY, MC, MC, filters={"contact_id", "billing", "is_active"})

# References
res(
    Zone, "zones", "Zones", REFS, [*REF, "lat", "lng", "radius_km"], [*REF, "lat", "lng", "radius_km"], filters={"code"}
)
ZF = ["from_zone_id", "to_zone_id", "price"]
res(ZoneFare, "zone-fares", "Tarifs de zone à zone", REFS, ZF, ZF, filters={"from_zone_id", "to_zone_id"})
res(
    ServiceLevel,
    "service-levels",
    "Niveaux de service",
    REFS,
    [*REF, "multiplier", "max_minutes"],
    [*REF, "multiplier", "max_minutes"],
    filters={"code"},
)
res(
    IncidentType,
    "incident-types",
    "Types d'incident",
    REFS,
    [*REF, "fails_delivery", "returns_to_sender"],
    [*REF, "fails_delivery", "returns_to_sender"],
    filters={"code"},
)

urlpatterns = [u for r in R for u in r.urls()]

from . import dashboard  # noqa: E402,F401  (registers the indicators of /apps/courier)

# Work lists kept in the menu although they belong to a parent record.
from omni.vertical import show_in_menu  # noqa: E402

show_in_menu(M, "stops", "incidents")

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("courier", "orders", "routes", "incidents", create="orders")
