"""API and generic screens of module 63 (/apps/vehicle_rental), grouped by sub-domain."""

import functools

from omni.core.permissions import ensure_perm
from omni.vertical import VResource

from . import services as s
from .models import (
    AdditionalDriver,
    Agreement,
    Branch,
    BranchRoute,
    Category,
    Damage,
    DamageType,
    Deposit,
    Downtime,
    Driver,
    DurationBand,
    Extension,
    Extra,
    FleetVehicle,
    Incident,
    Inspection,
    RentalExtra,
    Reservation,
    Season,
    TrafficFine,
    Transfer,
    VehicleDocument,
)
from .workflows import agreement_flow, fine_flow, fleet_flow, incident_flow, reservation_flow, transfer_flow

M = "vehicle_rental"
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
    R.append(VResource(model=model, endpoint=f"{M}/{slug}", module=M, label=label, group=group,
                       fields=[*BASE, *fields], writable=list(writable), **kw))


RENT, FLEET, AFTER, REFS = "Locations", "Flotte", "Après location", "Référentiels"

# Rentals
res(Reservation, "reservations", "Réservations", RENT,
    ["number", "customer_id", "driver_id", "category_id", "vehicle_id", "branch_out_id", "branch_in_id", "start",
     "end", "channel", "quoted_amount", "status", "status_reason"],
    ["customer_id", "driver_id", "category_id", "vehicle_id", "branch_out_id", "branch_in_id", "start", "end",
     "channel"],
    workflow=reservation_flow, validate=s.validate_reservation, ordering="start",
    numbering={"setting": "numbering.reservation_pattern", "name": "reservation"},
    filters={"status", "customer_id", "vehicle_id", "category_id", "branch_out_id", "start", "number"})
res(Agreement, "agreements", "Contrats de location", RENT,
    ["number", "reservation_id", "customer_id", "contract_id", "driver_id", "vehicle_id", "branch_out_id",
     "branch_in_id", "driver_name", "driver_birth_date", "licence_number", "licence_expires", "planned_start",
     "planned_end", "out_at", "in_at", "km_out", "km_in", "fuel_out", "fuel_in", "daily_rate", "excess", "deposit",
     "days", "extra_km", "rental_amount", "options_amount", "one_way_fee", "extras_amount", "invoice_id", "status",
     "status_reason"],
    ["customer_id", "contract_id", "driver_id", "vehicle_id", "branch_out_id", "branch_in_id", "driver_name",
     "driver_birth_date", "licence_number", "licence_expires", "planned_start", "planned_end"],
    workflow=agreement_flow, validate=s.validate_agreement, ordering="-planned_start",
    numbering={"setting": "numbering.agreement_pattern", "name": "agreement"},
    filters={"status", "customer_id", "vehicle_id", "driver_id", "number", "branch_out_id"},
    actions={"extend": guard("manage_agreement", s.extend)})
res(Inspection, "inspections", "États des lieux", RENT,
    ["agreement_id", "kind", "km", "fuel_eighths", "damages", "clean", "signed_by_customer"],
    ["agreement_id", "kind", "km", "fuel_eighths", "damages", "clean"],
    validate=s.validate_inspection, filters={"agreement_id", "kind"},
    actions={"sign": guard("change_inspection", s.sign)})
res(RentalExtra, "options", "Options vendues", RENT, ["agreement_id", "extra_id", "quantity", "unit_price", "amount"],
    ["agreement_id", "extra_id", "quantity", "unit_price"], validate=s.validate_option,
    filters={"agreement_id", "extra_id"})
res(AdditionalDriver, "additional-drivers", "Conducteurs additionnels", RENT, ["agreement_id", "driver_id"],
    ["agreement_id", "driver_id"], validate=s.validate_additional, filters={"agreement_id"})
res(Extension, "extensions", "Prolongations", RENT, ["agreement_id", "previous_end", "new_end", "reason"], [],
    filters={"agreement_id"}, ordering="-created_at")
res(Driver, "drivers", "Conducteurs", RENT,
    ["contact_id", "full_name", "birth_date", "licence_number", "licence_country", "licence_issued",
     "licence_expires", "id_document", "phone", "blacklisted", "blacklist_reason"],
    ["contact_id", "full_name", "birth_date", "licence_number", "licence_country", "licence_issued",
     "licence_expires", "id_document", "phone"],
    validate=s.validate_driver, ordering="full_name", filters={"full_name", "licence_number", "blacklisted"},
    actions={"refuse": guard("refuse_driver", s.refuse_driver),
             "reinstate": guard("refuse_driver", s.reinstate_driver)},
    action_perms=("refuse_driver",))

# Fleet
res(FleetVehicle, "vehicles", "Flotte", FLEET,
    ["plate", "category_id", "branch_id", "make", "model", "vin", "year", "colour", "acquired_on", "mileage",
     "fuel_eighths", "next_service_km", "insurance_until", "status", "status_reason"],
    ["plate", "category_id", "branch_id", "make", "model", "vin", "year", "colour", "acquired_on", "next_service_km",
     "insurance_until"],
    workflow=fleet_flow, ordering="plate", filters={"plate", "category_id", "branch_id", "status"})
res(VehicleDocument, "documents", "Documents des véhicules", FLEET,
    ["vehicle_id", "kind", "reference", "issuer", "valid_from", "valid_until"],
    ["vehicle_id", "kind", "reference", "issuer", "valid_from", "valid_until"],
    filters={"vehicle_id", "kind", "valid_until"}, ordering="valid_until")
res(Transfer, "transfers", "Transferts entre agences", FLEET,
    ["vehicle_id", "origin_id", "destination_id", "convoy_driver_id", "planned_at", "departed_at", "arrived_at",
     "km_out", "km_in", "status", "status_reason"],
    ["vehicle_id", "origin_id", "destination_id", "convoy_driver_id", "planned_at"],
    workflow=transfer_flow, validate=s.validate_transfer, ordering="-planned_at",
    filters={"vehicle_id", "status", "origin_id", "destination_id"})
res(Downtime, "downtimes", "Immobilisations", FLEET,
    ["vehicle_id", "kind", "reason", "starts_at", "expected_end", "ended_at", "garage_order_ref", "status"],
    ["expected_end"], ordering="-starts_at", filters={"vehicle_id", "kind", "status"},
    actions={"close": guard("manage_fleetvehicle", s.close_downtime)})

# After the rental
res(Deposit, "deposits", "Cautions", AFTER,
    ["agreement_id", "method", "amount", "reference", "retained_amount", "release_due", "closed_at", "status",
     "status_reason"],
    ["method", "reference"], filters={"status", "agreement_id", "release_due"},
    actions={"release": guard("manage_deposit", s.release_deposit),
             "retain": guard("manage_deposit", s.retain_deposit)},
    action_perms=("manage_deposit",))
res(Damage, "damages", "Dommages", AFTER,
    ["vehicle_id", "agreement_id", "damage_type_id", "zone", "description", "cost", "charged_amount", "invoice_id",
     "repair_ref", "status", "status_reason"],
    ["vehicle_id", "agreement_id", "damage_type_id", "zone", "description", "cost"],
    validate=s.validate_damage, filters={"vehicle_id", "agreement_id", "status"},
    actions={"charge": guard("manage_damage", s.charge_damage), "waive": guard("manage_damage", s.waive_damage),
             "repair": guard("manage_damage", s.repair_damage)},
    action_perms=("manage_damage",))
res(TrafficFine, "fines", "Contraventions", AFTER,
    ["vehicle_id", "offence_at", "reference", "authority", "offence", "amount", "agreement_id", "admin_fee",
     "invoice_id", "status", "status_reason"],
    ["vehicle_id", "offence_at", "reference", "authority", "offence", "amount"],
    workflow=fine_flow, validate=s.validate_fine, ordering="-offence_at",
    filters={"vehicle_id", "status", "agreement_id", "reference"})
res(Incident, "incidents", "Sinistres", AFTER,
    ["vehicle_id", "agreement_id", "kind", "occurred_at", "place", "description", "third_party", "police_report",
     "insurer_ref", "estimated_cost", "insurer_paid", "status", "status_reason"],
    ["vehicle_id", "kind", "occurred_at", "place", "description", "third_party", "police_report", "insurer_ref",
     "estimated_cost"],
    workflow=incident_flow, validate=s.validate_incident, ordering="-occurred_at",
    filters={"vehicle_id", "status", "kind"})

# References
res(Category, "categories", "Catégories et tarifs", REFS,
    [*REF, "acriss", "seats", "transmission", "daily_rate", "km_per_day", "extra_km_rate", "deposit", "excess",
     "min_driver_age", "min_licence_years"],
    [*REF, "acriss", "seats", "transmission", "daily_rate", "km_per_day", "extra_km_rate", "deposit", "excess",
     "min_driver_age", "min_licence_years"], filters={"code", "is_active"}, ordering="order")
res(Branch, "branches", "Agences", REFS, [*REF, "address", "phone", "opening_hours"],
    [*REF, "address", "phone", "opening_hours"], filters={"code", "is_active"}, ordering="order")
res(BranchRoute, "routes", "Allers simples autorisés", REFS, ["origin_id", "destination_id", "fee", "is_active"],
    ["origin_id", "destination_id", "fee", "is_active"], filters={"origin_id", "destination_id"})
res(Season, "seasons", "Saisons", REFS, [*REF, "starts_on", "ends_on", "multiplier"],
    [*REF, "starts_on", "ends_on", "multiplier"], filters={"is_active"}, ordering="starts_on")
res(DurationBand, "duration-bands", "Dégressivité par durée", REFS, [*REF, "min_days", "discount"],
    [*REF, "min_days", "discount"], filters={"is_active"}, ordering="min_days")
res(Extra, "extras", "Options et assurances", REFS,
    [*REF, "kind", "pricing", "price", "max_days", "excess_after", "quantity"],
    [*REF, "kind", "pricing", "price", "max_days", "excess_after", "quantity"], filters={"kind", "is_active"},
    ordering="order")
res(DamageType, "damage-types", "Barème des dommages", REFS, [*REF, "zone", "cost"], [*REF, "zone", "cost"],
    filters={"is_active"}, ordering="order")

urlpatterns = [u for r in R for u in r.urls()]

from . import dashboard  # noqa: E402,F401  (registers the indicators of /apps/vehicle_rental)

# Work lists kept in the menu although they belong to a parent record.
from omni.vertical import show_in_menu  # noqa: E402

show_in_menu(M, "inspections")

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("vehicle_rental", "reservations", "agreements", "vehicles", "inspections")
