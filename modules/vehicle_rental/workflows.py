"""Life cycles of module 63 (docs/05-etats.md)."""

from omni.events import bus
from omni.vertical import T, Workflow, declare

from . import services as s
from .models import Agreement, FleetVehicle, Incident, Reservation, TrafficFine, Transfer

M = "vehicle_rental"
declare(M, [   # emitted by actions and the daily task, not by transitions
    "vehicle_rental.agreement.overdue", "vehicle_rental.vehicle.unavailable", "vehicle_rental.vehicle.available",
    "vehicle_rental.damage.charged", "vehicle_rental.deposit.released", "vehicle_rental.service.due",
])

reservation_flow = Workflow(Reservation, M, {
    "confirm": T(("pending",), "confirmed", "manage_reservation", "vehicle_rental.reservation.confirmed"),
    "convert": T(("confirmed",), "converted", "manage_agreement"),
    "cancel": T(("pending", "confirmed"), "cancelled", "manage_reservation", reason=True),
    "no_show": T(("confirmed",), "no_show", "manage_reservation"),
}, guards={"confirm": s.guard_confirm}, effects={"convert": s.convert})

agreement_flow = Workflow(Agreement, M, {
    "open": T(("draft",), "open", "manage_agreement", "vehicle_rental.agreement.opened"),
    "return": T(("open",), "returned", "manage_agreement", "vehicle_rental.agreement.returned"),
    "cancel": T(("draft",), "cancelled", "manage_agreement", reason=True),
}, guards={"open": s.guard_open, "return": s.guard_return}, effects={"open": s.effect_open})

fleet_flow = Workflow(FleetVehicle, M, {
    "maintenance": T(("available",), "maintenance", "manage_fleetvehicle", "vehicle_rental.vehicle.maintenance",
                     reason=True),
    "release": T(("maintenance",), "available", "manage_fleetvehicle"),
    "retire": T(("available", "maintenance"), "retired", "manage_fleetvehicle", reason=True),
}, effects={"maintenance": s.effect_maintenance, "release": s.effect_release})

transfer_flow = Workflow(Transfer, M, {
    "depart": T(("planned",), "on_road", "manage_transfer"),
    "arrive": T(("on_road",), "arrived", "manage_transfer", "vehicle_rental.transfer.arrived"),
    "cancel": T(("planned", "on_road"), "cancelled", "manage_transfer", reason=True),
}, guards={"depart": s.guard_depart, "arrive": s.guard_arrive}, effects={"cancel": s.effect_cancel_transfer})

fine_flow = Workflow(TrafficFine, M, {
    "recharge": T(("received", "contested"), "recharged", "manage_trafficfine", "vehicle_rental.fine.recharged"),
    "designate": T(("received", "contested"), "designated", "manage_trafficfine", reason=True),
    "company": T(("received", "contested"), "company", "manage_trafficfine", reason=True),
    "contest": T(("received",), "contested", "manage_trafficfine", reason=True),
}, guards={"recharge": s.guard_recharge, "designate": s.guard_designate})

incident_flow = Workflow(Incident, M, {
    "to_insurer": T(("declared",), "insurer", "manage_incident", "vehicle_rental.incident.declared"),
    "close": T(("declared", "insurer"), "closed", "manage_incident", reason=True),
}, guards={"to_insurer": s.guard_to_insurer}, effects={"close": s.effect_close_incident})

bus.subscribe("garage.order.delivered", s.on_garage_delivered)   # RG18 vehicle back from the workshop (49)
