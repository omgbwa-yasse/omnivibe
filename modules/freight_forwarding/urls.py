"""API and generic screens of module 65 (/apps/freight_forwarding), grouped by sub-domain."""

import functools

from omni.core.permissions import ensure_perm
from omni.vertical import VResource

from . import services as s
from .models import (
    Advance,
    CargoClaim,
    Carrier,
    Charge,
    Container,
    CustomsRegime,
    Declaration,
    DeclarationLine,
    DocumentType,
    FreeTimeRule,
    Haulage,
    HsCode,
    Incoterm,
    Package,
    Place,
    Quotation,
    QuotationLine,
    Shipment,
    ShipmentDocument,
    Subcontract,
    Terminal,
    TrackingEvent,
)
from .workflows import (
    claim_flow,
    declaration_flow,
    haulage_flow,
    quotation_flow,
    shipment_flow,
    subcontract_flow,
)

M = "freight_forwarding"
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


FILES, CUSTOMS, MONEY, REFS = "Dossiers", "Douane", "Finances du dossier", "Référentiels"

# Files
SH = [
    "customer_id",
    "shipper",
    "consignee",
    "direction",
    "mode",
    "incoterm",
    "regime_id",
    "origin",
    "destination",
    "port_of_loading_id",
    "port_of_discharge_id",
    "carrier_ref_id",
    "terminal_id",
    "transport_document",
    "carrier",
    "eta",
    "arrived_on",
    "goods_description",
    "goods_value",
    "currency",
    "exchange_rate",
]
res(
    Shipment,
    "shipments",
    "Dossiers de transit",
    FILES,
    ["number", *SH, "chargeable_weight", "invoice_id", "status", "status_reason"],
    SH,
    workflow=shipment_flow,
    validate=s.validate_shipment,
    numbering={"setting": "numbering.shipment_pattern", "name": "shipment"},
    filters={"status", "customer_id", "number", "transport_document", "mode", "direction", "eta", "regime_id"},
    actions={
        "track": guard("change_shipment", s.track),
        "tracking": s.tracking,
        "margin": s.margin,
        "balance": s.balance_action,
    },
    extra={"missing_documents": lambda o: ", ".join(s.missing_documents(o))},
)
QF = ["customer_id", "direction", "mode", "incoterm", "origin", "destination", "goods_description"]
res(
    Quotation,
    "quotations",
    "Cotations",
    FILES,
    ["number", *QF, "valid_until", "total", "shipment_id", "status", "status_reason"],
    QF,
    workflow=quotation_flow,
    numbering={"setting": "numbering.quotation_pattern", "name": "quotation"},
    filters={"status", "customer_id", "number"},
)
res(
    QuotationLine,
    "quotation-lines",
    "Lignes de cotation",
    FILES,
    ["quotation_id", "kind", "label", "cost", "amount"],
    ["quotation_id", "kind", "label", "cost", "amount"],
    validate=s.validate_quote_line,
    filters={"quotation_id"},
)
res(
    ShipmentDocument,
    "documents",
    "Documents du dossier",
    FILES,
    ["shipment_id", "doc_type_id", "reference", "received_on", "state"],
    ["shipment_id", "doc_type_id", "reference", "received_on", "state"],
    validate=s.validate_document,
    filters={"shipment_id", "state", "doc_type_id"},
)
res(
    Package,
    "packages",
    "Colisage",
    FILES,
    ["shipment_id", "kind", "count", "gross_weight_kg", "volume_m3", "marks"],
    ["shipment_id", "kind", "count", "gross_weight_kg", "volume_m3", "marks"],
    validate=s.validate_package,
    filters={"shipment_id"},
)
CF = [
    "shipment_id",
    "number",
    "type",
    "seal",
    "gross_weight_kg",
    "free_days",
    "discharged_on",
    "gate_out_on",
    "returned_on",
]
res(
    Container,
    "containers",
    "Conteneurs",
    FILES,
    CF,
    CF,
    validate=s.validate_container,
    filters={"shipment_id", "number", "returned_on"},
    extra={"free_time": s.free_time},
)
HF = [
    "shipment_id",
    "container_id",
    "haulier_id",
    "truck_plate",
    "driver_name",
    "delivery_address",
    "planned_on",
    "cost",
]
res(
    Haulage,
    "haulages",
    "Transports de livraison",
    FILES,
    [*HF, "departed_at", "delivered_at", "received_by", "status", "status_reason"],
    HF,
    workflow=haulage_flow,
    validate=s.validate_haulage,
    ordering="planned_on",
    filters={"shipment_id", "status", "planned_on"},
)
res(
    TrackingEvent,
    "events",
    "Suivi",
    FILES,
    ["shipment_id", "date", "location", "code", "note", "visible_to_customer"],
    [],
    ordering="date",
    filters={"shipment_id", "code"},
)
CL = ["shipment_id", "kind", "against", "found_on", "description", "amount_claimed"]
res(
    CargoClaim,
    "claims",
    "Litiges marchandises",
    FILES,
    [*CL, "amount_settled", "status", "status_reason"],
    CL,
    workflow=claim_flow,
    validate=s.validate_claim,
    filters={"shipment_id", "status", "against"},
)

# Customs
res(
    Declaration,
    "declarations",
    "Déclarations en douane",
    CUSTOMS,
    ["shipment_id", "regime", "customs_reference", "duties", "taxes", "total", "receipt", "status"],
    ["shipment_id", "regime", "customs_reference"],
    workflow=declaration_flow,
    filters={"shipment_id", "status"},
)
DL = [
    "declaration_id",
    "hs_id",
    "hs_code",
    "description",
    "origin_country",
    "customs_value",
    "duty_rate",
    "vat_rate",
    "other_taxes_rate",
]
res(
    DeclarationLine,
    "declaration-lines",
    "Articles (codes SH)",
    CUSTOMS,
    DL,
    DL,
    validate=s.validate_line,
    filters={"declaration_id", "hs_code"},
)

# Money of the file
res(
    Charge,
    "charges",
    "Débours et prestations",
    MONEY,
    ["shipment_id", "kind", "label", "amount", "cost", "estimated", "receipt", "supplier_id"],
    ["shipment_id", "kind", "label", "amount", "cost", "receipt", "supplier_id"],
    validate=s.validate_charge,
    filters={"shipment_id", "kind", "estimated"},
)
AF = ["shipment_id", "received_on", "amount", "method", "reference"]
res(
    Advance,
    "advances",
    "Provisions du client",
    MONEY,
    AF,
    AF,
    validate=s.validate_advance,
    filters={"shipment_id", "method"},
)
SF = ["shipment_id", "supplier_id", "service", "cost", "resale_price", "rebill_as", "supplier_invoice"]
res(
    Subcontract,
    "subcontracts",
    "Sous-traitance",
    MONEY,
    [*SF, "status", "status_reason"],
    SF,
    workflow=subcontract_flow,
    filters={"shipment_id", "status", "supplier_id"},
)

# References
res(
    Incoterm,
    "incoterms",
    "Incoterms 2020",
    REFS,
    [*REF, "seller_pays_freight", "seller_pays_insurance", "sea_only", "risk_transfer"],
    [*REF, "seller_pays_freight", "seller_pays_insurance", "sea_only", "risk_transfer"],
    filters={"code"},
)
res(DocumentType, "document-types", "Types de documents", REFS, REF, REF, filters={"code"})
res(
    CustomsRegime,
    "regimes",
    "Régimes douaniers",
    REFS,
    [*REF, "direction"],
    [*REF, "direction"],
    filters={"code", "direction"},
    extra={"required_documents": lambda r: ", ".join(d.name for d in r.required_documents.all())},
)
res(
    Place,
    "places",
    "Ports et lieux",
    REFS,
    [*REF, "unlocode", "country", "kind"],
    [*REF, "unlocode", "country", "kind"],
    filters={"code", "kind", "country"},
)
res(
    Carrier,
    "carriers",
    "Compagnies et transporteurs",
    REFS,
    [*REF, "mode", "scac"],
    [*REF, "mode", "scac"],
    filters={"code", "mode"},
)
FT = ["carrier_id", "kind", "size", "free_days", "rate", "tier_days", "rate_after"]
res(FreeTimeRule, "free-time", "Franchises et surestaries", REFS, FT, FT, filters={"carrier_id", "kind"})
res(
    Terminal,
    "terminals",
    "Terminaux et magasinage",
    REFS,
    [*REF, "place_id", "storage_free_days", "storage_rate_20", "storage_rate_40"],
    [*REF, "place_id", "storage_free_days", "storage_rate_20", "storage_rate_40"],
    filters={"code"},
)
HS = ["code", "description", "duty_rate", "vat_rate", "other_taxes_rate"]
res(HsCode, "hs-codes", "Tarif (codes SH)", REFS, HS, HS, filters={"code"})

urlpatterns = [u for r in R for u in r.urls()]

from . import dashboard  # noqa: E402,F401  (registers the indicators of /apps/freight_forwarding)

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("freight_forwarding", "shipments", "quotations", "declarations", "events")
