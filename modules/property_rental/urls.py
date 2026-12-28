"""API and generic screens of module 48 (/apps/property_rental), grouped by sub-domain."""

from omni.vertical import VResource

from . import services as s
from .models import (
    Allocation,
    ChargeExpense,
    ChargeSettlement,
    ChargeType,
    DepositDeduction,
    Equipment,
    Guarantee,
    Incident,
    IndexSeries,
    IndexValue,
    Inspection,
    InspectionItem,
    Lease,
    ManagementMandate,
    OwnerStatement,
    OwnerStatementLine,
    Property,
    PropertyType,
    Reminder,
    ReminderLevel,
    RentCall,
    RentRevision,
    TenantPayment,
)
from .workflows import incident_flow, lease_flow, statement_flow

M = "property_rental"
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


PROPS, LEASES, MONEY, OWNERS, WORKS, REFS = (
    "Patrimoine",
    "Baux",
    "Loyers et encaissements",
    "Propriétaires",
    "Travaux et charges",
    "Référentiels",
)

# Properties
P = [
    "code",
    "name",
    "type_id",
    "parent_id",
    "mandate_id",
    "owner_id",
    "address",
    "city",
    "floor",
    "land_title",
    "surface",
    "rooms",
    "furnished",
    "water_meter",
    "power_meter",
    "reference_rent",
    "reference_charges",
]
res(
    Property,
    "properties",
    "Biens",
    PROPS,
    [*P, "status"],
    P,
    filters={"code", "status", "type_id", "parent_id", "owner_id", "mandate_id", "city"},
    ordering="code",
    validate=s.validate_property,
)
EQ = ["property_id", "name", "brand", "serial", "installed_on", "warranty_until", "condition"]
res(Equipment, "equipment", "Équipements", PROPS, EQ, EQ, filters={"property_id", "condition"}, ordering="name")

# Leases
L = [
    "kind",
    "property_id",
    "tenant_id",
    "guarantor_id",
    "contract_id",
    "start_date",
    "end_date",
    "periodicity",
    "payment_day",
    "rent",
    "charges",
    "charges_mode",
    "currency",
    "deposit",
    "index_series_id",
    "index_base",
    "indexation_rate",
    "notice_months",
]
res(
    Lease,
    "leases",
    "Baux",
    LEASES,
    [
        "number",
        *L,
        "deposit_received",
        "last_indexed_on",
        "notice_date",
        "deposit_refunded",
        "deposit_deductions",
        "deposit_refunded_on",
        "status",
        "status_reason",
    ],
    L,
    workflow=lease_flow,
    validate=s.validate_lease,
    filters={"status", "property_id", "tenant_id", "number", "start_date", "kind"},
    ordering="-start_date",
    numbering={"setting": "numbering.lease_pattern", "name": "lease", "date_field": "start_date"},
    actions={
        "index": s.index_rent,
        "issue_rent_call": lambda o, a, d: s.issue_rent_call(o, on=s._date(d.get("on")), actor=a),
        "receive_payment": s.receive_payment,
        "settle_charges": s.settle_charges,
        "deduct_degradations": s.deduct_degradations,
        "refund_deposit": s.refund_deposit,
    },
    action_perms=("issue_rentcall", "collect_rentcall"),
    extra={"arrears": lambda o: str(s.lease_arrears(o)), "degradations": s.degradations_text},
)
G = ["lease_id", "kind", "guarantor_id", "reference", "amount", "valid_until"]
res(Guarantee, "guarantees", "Garanties", LEASES, G, G, filters={"lease_id", "kind"})
RV = ["lease_id", "effective_on", "old_rent", "new_rent", "index_old", "index_new", "capped"]
res(RentRevision, "revisions", "Révisions de loyer", LEASES, RV, filters={"lease_id"}, ordering="-effective_on")
IN = ["lease_id", "kind", "date", "rooms", "meters", "keys", "notes"]
res(
    Inspection,
    "inspections",
    "États des lieux",
    LEASES,
    [*IN, "signed_by_tenant"],
    IN,
    filters={"lease_id", "kind"},
    ordering="-date",
    actions={"sign": s.sign_inspection, "copy_entry_items": s.copy_entry_items},
)
II = ["inspection_id", "room", "element", "state", "notes", "photo"]
res(InspectionItem, "inspection-items", "Éléments d'état des lieux", LEASES, II, II, filters={"inspection_id", "state"})
DD = ["lease_id", "reason", "amount", "item_id", "evidence"]
res(DepositDeduction, "deposit-deductions", "Retenues sur dépôt", LEASES, DD, DD, filters={"lease_id"})

# Money
res(
    RentCall,
    "rent-calls",
    "Appels de loyer et quittances",
    MONEY,
    [
        "lease_id",
        "kind",
        "label",
        "period_start",
        "period_end",
        "due_date",
        "rent",
        "charges",
        "total",
        "amount_paid",
        "invoice_id",
        "receipt_number",
        "status",
        "status_reason",
        "reminders_sent",
    ],
    filters={"status", "lease_id", "due_date", "period_start", "kind"},
    ordering="-period_start",
    actions={"pay": s.pay_rent, "cancel_call": s.cancel_call},
    action_perms=("collect_rentcall", "issue_rentcall"),
    extra={"balance": lambda c: str(c.balance)},
)
res(
    TenantPayment,
    "payments",
    "Encaissements",
    MONEY,
    ["number", "lease_id", "date", "amount", "method", "reference", "allocated"],
    filters={"lease_id", "method", "date", "number"},
    ordering="-date",
    extra={"unallocated": lambda p: str(p.unallocated)},
)
res(
    Allocation, "allocations", "Lettrage", MONEY, ["payment_id", "call_id", "amount"], filters={"payment_id", "call_id"}
)
res(
    Reminder,
    "reminders",
    "Relances",
    MONEY,
    ["call_id", "level_id", "sent_on", "balance", "fee_call_id"],
    filters={"call_id", "level_id"},
    ordering="-sent_on",
)

# Owners
MD = ["owner_id", "start_date", "end_date", "fee_rate", "fee_basis", "payout_day", "bank_account", "origin"]
res(
    ManagementMandate,
    "mandates",
    "Mandats de gestion",
    OWNERS,
    ["number", *MD, "state"],
    MD,
    filters={"owner_id", "state", "number"},
    ordering="-start_date",
    validate=s.validate_mandate,
    actions={"build_statement": s.build_statement, "end_mandate": s.end_mandate},
    action_perms=("add_ownerstatement",),
)
res(
    OwnerStatement,
    "statements",
    "Relevés de gérance",
    OWNERS,
    [
        "number",
        "mandate_id",
        "period_start",
        "period_end",
        "collected",
        "fees",
        "expenses",
        "net",
        "paid_on",
        "payment_reference",
        "status",
    ],
    workflow=statement_flow,
    filters={"mandate_id", "status", "period_start"},
    ordering="-period_start",
)
res(
    OwnerStatementLine,
    "statement-lines",
    "Lignes de relevé",
    OWNERS,
    ["statement_id", "kind", "label", "amount", "property_id"],
    filters={"statement_id", "kind"},
)

# Works and charges
INC = [
    "property_id",
    "lease_id",
    "equipment_id",
    "title",
    "description",
    "urgency",
    "supplier_id",
    "charged_to",
    "cost",
]
res(
    Incident,
    "incidents",
    "Incidents et travaux",
    WORKS,
    [*INC, "under_warranty", "done_on", "status", "status_reason", "created_at"],
    INC,
    workflow=incident_flow,
    validate=s.validate_incident,
    filters={"status", "property_id", "lease_id", "urgency"},
    ordering="-created_at",
)
CE = ["property_id", "type_id", "date", "label", "amount", "supplier_id"]
res(
    ChargeExpense,
    "expenses",
    "Dépenses de charges",
    WORKS,
    CE,
    CE,
    filters={"property_id", "type_id"},
    ordering="-date",
)
res(
    ChargeSettlement,
    "settlements",
    "Régularisations de charges",
    WORKS,
    ["lease_id", "year", "provisions", "actual", "balance", "call_id", "state"],
    filters={"lease_id", "year", "state"},
    ordering="-year",
)

# Reference data
res(
    PropertyType,
    "property-types",
    "Types de biens",
    REFS,
    [*REF, "is_residential"],
    [*REF, "is_residential"],
    filters={"code", "is_active"},
    ordering="order",
)
res(
    ChargeType,
    "charge-types",
    "Types de charges",
    REFS,
    [*REF, "recoverable"],
    [*REF, "recoverable"],
    filters={"code"},
    ordering="order",
)
RL = [*REF, "days_late", "fee", "message"]
res(ReminderLevel, "reminder-levels", "Niveaux de relance", REFS, RL, RL, filters={"code"}, ordering="days_late")
res(IndexSeries, "index-series", "Indices de révision", REFS, REF, REF, filters={"code"}, ordering="order")
IV = ["series_id", "period", "value"]
res(IndexValue, "index-values", "Valeurs d'indice", REFS, IV, IV, filters={"series_id"}, ordering="-period")

urlpatterns = [u for r in R for u in r.urls()]

from . import dashboard  # noqa: E402,F401  (registers the indicators of /apps/property_rental)

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("property_rental", "leases", "rent-calls", "payments", "reminders")
