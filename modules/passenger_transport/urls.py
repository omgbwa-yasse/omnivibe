"""API and generic screens of module 64 (/apps/passenger_transport), grouped by sub-domain."""

import functools

from omni.core.permissions import ensure_perm
from omni.vertical import VResource

from . import services as s
from .models import (
    Baggage,
    Bus,
    BusDocument,
    CashRemittance,
    Complaint,
    CrewMember,
    Fare,
    Line,
    LineStop,
    Parcel,
    ParcelEvent,
    PassengerType,
    SeatHold,
    SeatLayout,
    Station,
    Ticket,
    Timetable,
    TravelClass,
    Trip,
    TripCrew,
    TripExpense,
    TripIncident,
)
from .workflows import bus_flow, complaint_flow, parcel_flow, remittance_flow, ticket_flow, trip_flow

M = "passenger_transport"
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


SALES, TRIPS, PARCELS, NET, FLEET = "Ventes", "Voyages", "Colis", "Réseau", "Flotte et équipages"

# Sales
res(Ticket, "tickets", "Billets", SALES,
    ["number", "trip_id", "origin_id", "destination_id", "passenger_name", "passenger_phone", "id_document",
     "passenger_type_id", "seat", "price", "refunded", "sold_at_station_id", "channel", "sale_ref", "boarded_at",
     "status", "status_reason"],
    [], workflow=ticket_flow, filters={"trip_id", "status", "number", "sold_at_station_id"}, ordering="-created_at")
res(SeatHold, "holds", "Places réservées", SALES,
    ["trip_id", "origin_id", "destination_id", "seat", "passenger_name", "passenger_phone", "expires_at",
     "ticket_id", "status"],
    [], filters={"trip_id", "status"}, ordering="expires_at",
    actions={"sell": guard("sell_ticket", s.sell_hold), "release": guard("sell_ticket", s.release_hold)},
    action_perms=("sell_ticket",))
res(Baggage, "baggage", "Bagages", SALES, ["ticket_id", "tag", "pieces", "weight_kg", "excess_fee", "sale_ref"],
    ["ticket_id", "pieces", "weight_kg"], validate=s.validate_baggage, filters={"ticket_id", "tag"},
    actions={"pay": guard("sell_ticket", s.pay_baggage)})
res(CashRemittance, "remittances", "Versements d'agence", SALES,
    ["station_id", "day", "agent_id", "expected", "declared", "gap", "bank_ref", "status", "status_reason"],
    ["station_id", "day", "agent_id", "declared", "bank_ref"], workflow=remittance_flow,
    validate=s.validate_remittance, filters={"station_id", "day", "status", "agent_id"}, ordering="-day")
res(Complaint, "complaints", "Réclamations", SALES,
    ["kind", "ticket_id", "parcel_id", "customer_name", "customer_phone", "description", "answer", "compensation",
     "due_on", "status", "status_reason"],
    ["kind", "ticket_id", "parcel_id", "customer_name", "customer_phone", "description", "answer", "compensation"],
    workflow=complaint_flow, validate=s.validate_complaint, filters={"status", "kind"}, ordering="due_on")

# Trips
res(Trip, "trips", "Départs", TRIPS,
    ["line_id", "bus_id", "timetable_id", "driver_id", "departure", "departed_at", "arrived_at", "km_out", "km_in",
     "delay_minutes", "status", "status_reason"],
    ["line_id", "bus_id", "driver_id", "departure"], workflow=trip_flow, validate=s.validate_trip,
    filters={"line_id", "bus_id", "status", "departure"}, ordering="departure",
    actions={"sell": s.sell_action, "hold": guard("sell_ticket", s.hold_seat), "scan": guard("operate_trip", s.scan),
             "manifest": guard("view_trip", s.manifest), "result": guard("view_trip", s.result_action)},
    action_perms=("sell_ticket",))
res(TripCrew, "crew", "Équipages des départs", TRIPS, ["trip_id", "member_id", "driving_minutes"],
    ["trip_id", "member_id", "driving_minutes"], validate=s.validate_crew, filters={"trip_id", "member_id"})
res(TripIncident, "incidents", "Incidents de route", TRIPS,
    ["trip_id", "kind", "occurred_at", "place", "delay_minutes", "description"],
    ["trip_id", "kind", "occurred_at", "place", "delay_minutes", "description"], validate=s.validate_incident,
    filters={"trip_id", "kind"}, ordering="-occurred_at")
res(TripExpense, "expenses", "Frais de voyage", TRIPS, ["trip_id", "kind", "amount", "receipt", "description"],
    ["trip_id", "kind", "amount", "receipt", "description"], filters={"trip_id", "kind"})

# Parcels
res(Parcel, "parcels", "Colis", PARCELS,
    ["number", "trip_id", "sender_id", "receiver_name", "receiver_phone", "origin_id", "destination_id",
     "description", "weight_kg", "declared_value", "price", "storage_fee", "invoice_id", "arrived_at",
     "delivered_at", "status", "status_reason"],
    ["trip_id", "sender_id", "receiver_name", "receiver_phone", "origin_id", "destination_id", "description",
     "weight_kg", "declared_value"],
    workflow=parcel_flow, validate=s.validate_parcel, actions={"invoice": s.invoice_parcel},
    numbering={"setting": "numbering.parcel_pattern", "name": "parcel"},
    filters={"trip_id", "status", "number", "destination_id", "origin_id"}, ordering="-created_at")
res(ParcelEvent, "parcel-events", "Suivi des colis", PARCELS, ["parcel_id", "status", "station_id", "at", "note"], [],
    filters={"parcel_id", "status"}, ordering="-at")

# Network
res(Station, "stations", "Gares et agences", NET, ["code", "name", "city", "address", "phone", "parcel_desk"],
    ["code", "name", "city", "address", "phone", "parcel_desk"], filters={"code", "city"})
res(Line, "lines", "Lignes", NET, ["code", "name", "distance_km", "is_active"],
    ["code", "name", "distance_km", "is_active"], filters={"code", "is_active"})
res(LineStop, "stops", "Arrêts", NET, ["line_id", "station_id", "order", "minutes_from_start"],
    ["line_id", "station_id", "order", "minutes_from_start"], filters={"line_id"}, ordering="order")
res(Fare, "fares", "Tarifs", NET, ["line_id", "origin_id", "destination_id", "price", "approved_ref"],
    ["line_id", "origin_id", "destination_id", "price", "approved_ref"], filters={"line_id", "origin_id",
                                                                               "destination_id"})
res(Timetable, "timetables", "Horaires-types", NET,
    ["line_id", "departure_time", "weekdays", "bus_id", "valid_from", "valid_until", "is_active"],
    ["line_id", "departure_time", "weekdays", "bus_id", "valid_from", "valid_until", "is_active"],
    filters={"line_id", "is_active"}, ordering="departure_time",
    actions={"generate": guard("change_trip", s.generate_action)})
res(PassengerType, "passenger-types", "Types de voyageurs", NET, [*REF, "discount", "proof_required"],
    [*REF, "discount", "proof_required"], filters={"is_active"}, ordering="order")

# Fleet and crews
res(Bus, "buses", "Bus", FLEET,
    ["plate", "seats", "comfort", "travel_class_id", "layout_id", "make", "parcel_capacity_kg", "mileage",
     "garage_order_ref", "status", "status_reason"],
    ["plate", "seats", "comfort", "travel_class_id", "layout_id", "make", "parcel_capacity_kg", "mileage"],
    workflow=bus_flow, filters={"plate", "comfort", "status"}, ordering="plate")
res(BusDocument, "bus-documents", "Documents des bus", FLEET, ["bus_id", "kind", "reference", "valid_until"],
    ["bus_id", "kind", "reference", "valid_until"], filters={"bus_id", "kind"}, ordering="valid_until")
res(CrewMember, "crew-members", "Chauffeurs et hôtesses", FLEET,
    ["contact_id", "full_name", "role", "licence_number", "licence_category", "licence_expires", "medical_until",
     "phone", "is_active"],
    ["contact_id", "full_name", "role", "licence_number", "licence_category", "licence_expires", "medical_until",
     "phone", "is_active"], filters={"role", "is_active"}, ordering="full_name")
res(TravelClass, "classes", "Classes de voyage", FLEET, [*REF, "coefficient", "free_baggage_kg"],
    [*REF, "coefficient", "free_baggage_kg"], filters={"is_active"}, ordering="order")
res(SeatLayout, "layouts", "Plans de places", FLEET, [*REF, "rows", "per_row", "blocked"],
    [*REF, "rows", "per_row", "blocked"], filters={"is_active"}, ordering="order")

urlpatterns = [u for r in R for u in r.urls()]

from . import dashboard  # noqa: E402,F401  (registers the indicators of /apps/passenger_transport)

# Work lists kept in the menu although they belong to a parent record.
from omni.vertical import show_in_menu  # noqa: E402

show_in_menu(M, "holds")

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("passenger_transport", "tickets", "trips", "parcels", create="tickets")
