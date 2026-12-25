from omni.vertical import T, Workflow, declare

from . import services as s
from .models import Stocking, Trip

M = "fishery"
declare(M, ["fishery.unit.density_alert", "fishery.water.alert"])
stocking_flow = Workflow(Stocking, M, {
    "close": T(("growing",), "harvested", "change_stocking", "fishery.stocking.harvested"),
})
trip_flow = Workflow(Trip, M, {
    "land": T(("at_sea",), "landed", "change_trip", "fishery.trip.landed"),
}, guards={"land": s.guard_land})
