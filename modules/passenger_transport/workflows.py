"""Life cycles of module 64 (docs/05-etats.md): trip, ticket, parcel, bus, station remittance, complaint."""

from django.db.models.signals import post_save

from omni.events import bus as event_bus
from omni.vertical import T, Workflow, declare

from . import services as s
from .models import Bus, CashRemittance, Complaint, Parcel, Ticket, Trip

M = "passenger_transport"
declare(M, [   # emitted by actions and the daily task, not by transitions
    "passenger_transport.ticket.sold", "passenger_transport.parcel.arrived", "passenger_transport.parcel.uncollected",
    "passenger_transport.trip.delayed", "passenger_transport.cash.gap", "passenger_transport.bus.unavailable",
])

trip_flow = Workflow(Trip, M, {
    "board": T(("scheduled",), "boarding", "operate_trip"),
    "depart": T(("boarding",), "departed", "operate_trip", "passenger_transport.trip.departed"),
    "arrive": T(("departed",), "arrived", "operate_trip", "passenger_transport.trip.arrived"),
    "cancel": T(("scheduled", "boarding"), "cancelled", "cancel_trip", "passenger_transport.trip.cancelled",
                reason=True),
}, guards={"depart": s.guard_depart},
    effects={"depart": s.effect_depart, "arrive": s.effect_arrive, "cancel": s.effect_cancel_trip})

ticket_flow = Workflow(Ticket, M, {
    "board": T(("paid",), "boarded", "operate_trip"),
    "cancel": T(("paid",), "cancelled", "sell_ticket", "passenger_transport.ticket.cancelled", reason=True),
}, guards={"board": s.guard_board, "cancel": s.guard_cancel_ticket})

parcel_flow = Workflow(Parcel, M, {
    "deliver": T(("arrived",), "delivered", "change_parcel", "passenger_transport.parcel.delivered"),
    "return": T(("registered", "arrived"), "returned", "change_parcel", reason=True),
}, guards={"deliver": s.guard_deliver_parcel},
    effects={"deliver": s.effect_deliver_parcel, "return": s.effect_return_parcel})

bus_flow = Workflow(Bus, M, {
    "maintenance": T(("in_service",), "maintenance", "manage_bus", reason=True),
    "back_in_service": T(("maintenance",), "in_service", "manage_bus"),
    "retire": T(("in_service", "maintenance"), "retired", "manage_bus", reason=True),
}, guards={"maintenance": s.guard_maintenance},
    effects={"maintenance": s.effect_maintenance, "back_in_service": s.effect_back_in_service})

remittance_flow = Workflow(CashRemittance, M, {
    "validate": T(("open", "disputed"), "validated", "check_cash", "passenger_transport.cash.validated"),
    "dispute": T(("open",), "disputed", "check_cash", reason=True),
}, guards={"validate": s.guard_validate_remittance, "dispute": s.guard_dispute})

complaint_flow = Workflow(Complaint, M, {
    "answer": T(("open",), "answered", "handle_complaint"),
    "close": T(("open", "answered"), "closed", "handle_complaint", reason=True),
}, guards={"answer": s.guard_answer})

post_save.connect(s.on_parcel_created, sender=Parcel, dispatch_uid="pt_parcel_registered")
event_bus.subscribe("garage.order.delivered", s.on_garage_delivered)   # bus back from the workshop (49)
