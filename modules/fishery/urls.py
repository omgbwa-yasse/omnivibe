from omni.vertical import VResource

from . import services as s
from .models import (Catch, ClosedSeason, FeedLog, FirstSale, FishSpecies, Licence, Quota, Sampling, Stocking, Trip,
                     Unit, Vessel, WaterReading)
from .workflows import stocking_flow, trip_flow

M = "fishery"
REF = ["code", "name", "order", "is_active"]


def V(model, ep, label, fields, writable, filters=frozenset(), **kw):
    return VResource(model=model, endpoint=f"{M}/{ep}", module=M, label=label, fields=["id", "entity_id", *fields],
                     writable=writable, filters=set(filters), **kw)


ST = ["code", "unit_id", "species_id", "stocked_on", "initial_count", "initial_avg_g", "fingerling_cost"]
WR = ["unit_id", "at", "oxygen_mg_l", "temperature_c", "ph", "ammonia_mg_l"]
R = [
    V(FishSpecies, "species", "Espèces", [*REF, "min_size_cm"], [*REF, "min_size_cm"], {"is_active"}),
    V(Unit, "units", "Bassins et cages", ["code", "kind", "volume_m3", "max_density_kg_m3"],
      ["code", "kind", "volume_m3", "max_density_kg_m3"], {"kind"}),
    V(Stocking, "stockings", "Lots en élevage", [*ST, "count", "avg_g", "harvested_kg", "status"], ST,
      {"unit_id", "status"}, workflow=stocking_flow, validate=s.validate_stocking,
      actions={"sample": s.sample, "feed": s.feed, "harvest": s.harvest, "report": s.stocking_report}),
    V(FeedLog, "feeds", "Nourrissage", ["stocking_id", "date", "product_id", "quantity_kg", "cost"], [], {"stocking_id"}),
    V(Sampling, "samplings", "Pêches de contrôle", ["stocking_id", "date", "fish_weighed", "total_g", "dead"], [],
      {"stocking_id"}),
    V(WaterReading, "water", "Qualité de l'eau", [*WR, "alerts"], WR, {"unit_id"}, validate=s.validate_reading),
    V(Vessel, "vessels", "Navires", ["name", "registration", "length_m", "kind", "owner_id"],
      ["name", "registration", "length_m", "kind", "owner_id"], {"kind"}),
    V(Licence, "licences", "Licences", ["vessel_id", "number", "valid_from", "valid_to", "gear", "zone", "fee"],
      ["vessel_id", "number", "valid_from", "valid_to", "gear", "zone", "fee"], {"vessel_id"}, group="Configuration", in_menu=True),
    V(ClosedSeason, "closed-seasons", "Repos biologique", ["species_id", "start", "end", "zone"],
      ["species_id", "start", "end", "zone"], {"species_id"}),
    V(Quota, "quotas", "Quotas", ["vessel_id", "species_id", "year", "tonnes"], ["vessel_id", "species_id", "year", "tonnes"],
      {"year", "species_id"}),
    V(Trip, "trips", "Marées", ["vessel_id", "departed_at", "returned_at", "zone", "gear", "crew", "fuel_cost", "status"],
      ["vessel_id", "departed_at", "zone", "gear", "crew", "fuel_cost"], {"vessel_id", "status"},
      workflow=trip_flow, validate=s.validate_trip),
    V(Catch, "catches", "Journal de pêche", ["trip_id", "species_id", "weight_kg", "undersized_kg", "sold_kg", "revenue"],
      ["trip_id", "species_id", "weight_kg", "undersized_kg"], {"trip_id", "species_id"}, validate=s.validate_catch,
      actions={"sell": s.first_sale}, action_perms=("sell_catch",)),
    V(FirstSale, "first-sales", "Premières ventes", ["catch_id", "buyer_id", "weight_kg", "price_kg", "invoice_number"],
      [], {"catch_id"}),
]
urlpatterns = [u for r in R for u in r.urls()]

from . import dashboard  # noqa: E402,F401  (registers the indicators of /apps/fishery)

# Work lists kept in the menu although they belong to a parent record.
from omni.vertical import show_in_menu  # noqa: E402

show_in_menu(M, "catches")

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("fishery", "trips", "catches", "stockings")
