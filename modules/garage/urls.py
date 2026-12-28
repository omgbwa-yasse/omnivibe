"""API and generic screens of module 49 (/apps/garage), grouped by sub-domain."""

import functools

from omni.core.permissions import ensure_perm
from omni.vertical import REGISTRY, VResource

from . import services as s
from .models import (
    Bay,
    Booking,
    CheckIn,
    CourtesyLoan,
    CourtesyVehicle,
    InspectionPoint,
    Job,
    LabourRate,
    Operation,
    PartRequest,
    QualityCheck,
    Quote,
    RecallCampaign,
    RecallMatch,
    RepairLine,
    RepairOrder,
    ServicePlan,
    ServicePlanItem,
    ServiceReminder,
    Sublet,
    TimeEntry,
    Vehicle,
    Warranty,
    WarrantyClaim,
)
from .workflows import booking_flow, claim_flow, order_flow

M = "garage"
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


WORK, AFTER, REFS, FLEET = "Atelier", "Après-vente", "Référentiels", "Clients et véhicules"

# Workshop
res(
    RepairOrder,
    "orders",
    "Ordres de réparation",
    WORK,
    [
        "number",
        "vehicle_id",
        "date_in",
        "mileage_in",
        "complaint",
        "diagnosis",
        "promised_on",
        "advisor_id",
        "bay_id",
        "source",
        "source_ref",
        "total",
        "invoice_id",
        "status",
        "status_reason",
    ],
    ["vehicle_id", "date_in", "mileage_in", "complaint", "diagnosis", "promised_on", "advisor_id", "bay_id", "source"],
    workflow=order_flow,
    validate=s.validate_order,
    ordering="-date_in",
    numbering={"setting": "numbering.order_pattern", "name": "order", "date_field": "date_in"},
    filters={"status", "vehicle_id", "date_in", "number", "bay_id", "advisor_id", "source"},
    actions={
        "checkin": guard("change_repairorder", s.checkin),
        "requote": guard("change_repairorder", s.requote),
        "quality_check": guard("check_repairorder", s.quality_check),
    },
    action_perms=("check_repairorder",),
)
res(
    Booking,
    "bookings",
    "Rendez-vous atelier",
    WORK,
    ["vehicle_id", "start", "hours", "bay_id", "request", "order_id", "status", "status_reason"],
    ["vehicle_id", "start", "hours", "bay_id", "request"],
    workflow=booking_flow,
    validate=s.validate_booking,
    ordering="start",
    filters={"status", "vehicle_id", "bay_id", "start"},
)
res(
    Job,
    "jobs",
    "Opérations",
    WORK,
    [
        "order_id",
        "operation_id",
        "description",
        "rate_id",
        "standard_hours",
        "technician_id",
        "bay_id",
        "worked_hours",
        "status",
    ],
    ["order_id", "operation_id", "description", "rate_id", "standard_hours", "technician_id", "bay_id"],
    validate=s.validate_job,
    filters={"order_id", "technician_id", "status"},
    actions={
        "clock_in": guard("work_repairorder", s.clock_in),
        "clock_out": guard("work_repairorder", s.clock_out),
        "finish": guard("work_repairorder", s.finish_job),
        "cancel": guard("change_repairorder", s.cancel_job),
        "add_parts": guard("change_repairorder", s.add_catalogue_parts),
    },
)
res(
    RepairLine,
    "lines",
    "Lignes (main-d'œuvre, pièces)",
    WORK,
    [
        "order_id",
        "kind",
        "job_id",
        "product_id",
        "description",
        "quantity",
        "unit_price",
        "technician_id",
        "warranty_days",
        "under_warranty",
        "stock_move_id",
    ],
    ["order_id", "kind", "product_id", "description", "quantity", "unit_price", "technician_id", "warranty_days"],
    validate=s.validate_line,
    filters={"order_id", "kind", "technician_id"},
    extra={"amount": lambda x: str(x.amount)},
)
res(
    Quote,
    "quotes",
    "Devis",
    WORK,
    ["order_id", "version", "total", "lines", "valid_until", "accepted_by", "decided_at", "status", "status_reason"],
    [],
    filters={"order_id", "status"},
    actions={
        "accept": guard("change_repairorder", s.accept_quote),
        "refuse": guard("change_repairorder", s.refuse_quote),
    },
)
res(
    CheckIn,
    "checkins",
    "Réceptions (état des lieux)",
    WORK,
    ["order_id", "at", "fuel_eighths", "damages", "belongings", "points", "signed_by", "signed_at"],
    ["fuel_eighths", "damages", "belongings", "points", "signed_by"],
    filters={"order_id"},
)
res(
    TimeEntry,
    "times",
    "Pointages",
    WORK,
    ["job_id", "technician_id", "started_at", "ended_at", "hours"],
    [],
    filters={"job_id", "technician_id"},
    ordering="-started_at",
)
res(
    PartRequest,
    "part-requests",
    "Pièces à commander",
    WORK,
    ["order_id", "product_id", "quantity", "supplier_id", "expected_on", "purchase_order_id", "status"],
    ["order_id", "product_id", "quantity", "supplier_id", "expected_on"],
    filters={"order_id", "status"},
    actions={
        "order_part": guard("change_repairorder", s.order_part),
        "receive": guard("change_repairorder", s.receive_part),
    },
)
res(
    Sublet,
    "sublets",
    "Sous-traitance",
    WORK,
    ["order_id", "supplier_id", "description", "cost", "price", "line_id", "status"],
    ["order_id", "supplier_id", "description", "cost", "price"],
    filters={"order_id", "status"},
    actions={
        "send": guard("change_repairorder", s.send_sublet),
        "return": guard("change_repairorder", s.return_sublet),
    },
)
res(
    QualityCheck,
    "quality-checks",
    "Contrôles qualité",
    WORK,
    ["order_id", "checked_by_id", "at", "road_test_km", "points", "result", "notes"],
    [],
    filters={"order_id", "result"},
    ordering="-at",
)
res(
    CourtesyLoan,
    "courtesy-loans",
    "Prêts de véhicules de courtoisie",
    WORK,
    [
        "order_id",
        "vehicle_id",
        "driver_licence",
        "out_at",
        "mileage_out",
        "fuel_out",
        "back_at",
        "mileage_back",
        "fuel_back",
        "damages",
        "status",
    ],
    ["order_id", "vehicle_id", "driver_licence", "out_at", "mileage_out", "fuel_out"],
    validate=s.validate_loan,
    filters={"order_id", "vehicle_id", "status"},
    actions={"return": guard("change_repairorder", s.return_loan)},
)

# Customers and vehicles
res(
    Vehicle,
    "vehicles",
    "Véhicules clients",
    FLEET,
    [
        "customer_id",
        "plate",
        "vin",
        "make",
        "model",
        "year",
        "fuel",
        "colour",
        "engine",
        "first_registration",
        "service_plan_id",
        "mileage",
        "mileage_on",
        "next_service_km",
        "next_service_date",
        "notes",
    ],
    [
        "customer_id",
        "plate",
        "vin",
        "make",
        "model",
        "year",
        "fuel",
        "colour",
        "engine",
        "first_registration",
        "service_plan_id",
        "next_service_km",
        "next_service_date",
        "notes",
    ],
    validate=s.validate_vehicle,
    filters={"plate", "customer_id", "make", "vin"},
    ordering="plate",
    actions={"history": guard("view_vehicle", s.vehicle_history)},
)

# After-sales
res(
    Warranty,
    "warranties",
    "Garanties",
    AFTER,
    ["vehicle_id", "order_id", "line_id", "description", "start", "end", "km_limit"],
    [],
    filters={"vehicle_id", "order_id"},
    ordering="-end",
)
res(
    WarrantyClaim,
    "claims",
    "Retours sous garantie",
    AFTER,
    ["warranty_id", "date", "mileage", "description", "order_id", "status", "status_reason"],
    ["warranty_id", "date", "mileage", "description"],
    workflow=claim_flow,
    validate=s.validate_claim,
    filters={"warranty_id", "status"},
)
res(
    ServiceReminder,
    "reminders",
    "Rappels d'entretien",
    AFTER,
    ["vehicle_id", "due_date", "due_km", "reason", "sent_at", "status"],
    ["vehicle_id", "due_date", "due_km", "reason"],
    filters={"vehicle_id", "status"},
    ordering="due_date",
    actions={"send": guard("change_servicereminder", s.send_reminder)},
)
res(
    RecallCampaign,
    "recalls",
    "Campagnes de rappel",
    AFTER,
    [*REF, "make", "model", "year_from", "year_to", "vin_prefix", "operation_id", "reference", "ends_on"],
    [*REF, "make", "model", "year_from", "year_to", "vin_prefix", "operation_id", "reference", "ends_on"],
    filters={"is_active", "make"},
    actions={"scan": guard("change_recallcampaign", s.scan_recalls)},
)
res(
    RecallMatch,
    "recall-matches",
    "Véhicules concernés par un rappel",
    AFTER,
    ["campaign_id", "vehicle_id", "order_id", "status"],
    [],
    filters={"campaign_id", "vehicle_id", "status"},
)

# References
res(Bay, "bays", "Ponts et postes", REFS, [*REF, "kind"], [*REF, "kind"], filters={"is_active"})
res(LabourRate, "rates", "Taux horaires", REFS, [*REF, "hourly_rate"], [*REF, "hourly_rate"], filters={"is_active"})
res(
    Operation,
    "operations",
    "Barème des opérations",
    REFS,
    [*REF, "rate_id", "standard_hours", "warranty_days", "parts"],
    [*REF, "rate_id", "standard_hours", "warranty_days", "parts"],
    filters={"is_active", "rate_id"},
    actions={"price": guard("view_operation", s.operation_hint)},
)
res(
    ServicePlan,
    "service-plans",
    "Plans d'entretien",
    REFS,
    [*REF, "interval_km", "interval_months"],
    [*REF, "interval_km", "interval_months"],
    filters={"is_active"},
)
res(
    ServicePlanItem,
    "service-plan-items",
    "Opérations des plans",
    REFS,
    ["plan_id", "operation_id", "every_n_services"],
    ["plan_id", "operation_id", "every_n_services"],
    filters={"plan_id"},
)
res(
    InspectionPoint,
    "inspection-points",
    "Points de contrôle",
    REFS,
    [*REF, "stage"],
    [*REF, "stage"],
    filters={"is_active", "stage"},
)
res(
    CourtesyVehicle,
    "courtesy-vehicles",
    "Véhicules de courtoisie",
    REFS,
    [*REF, "plate", "make", "mileage"],
    [*REF, "plate", "make"],
    filters={"is_active"},
)

urlpatterns = [u for r in R for u in r.urls()]

from . import dashboard  # noqa: E402,F401  (registers the indicators of /apps/garage)

assert [r.endpoint for r in REGISTRY[M]] == [r.endpoint for r in R]

# Work lists kept in the menu although they belong to a parent record.
from omni.vertical import show_in_menu  # noqa: E402

show_in_menu(M, "jobs", "quotes", "part-requests", "sublets", "reminders")

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("garage", "orders", "bookings", "quotes", "part-requests")
