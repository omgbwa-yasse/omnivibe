from omni.vertical import VResource

from . import services as s
from .models import Crop, CropCycle, HarvestLot, InputUse, LotSale, Operation, OperationType, Plot, Season
from .workflows import cycle_flow

M = "farming"
REF = ["code", "name", "order", "is_active"]
PL = ["code", "name", "area_ha", "soil", "irrigated", "tenure", "geometry", "organic"]
CY = ["plot_id", "season_id", "crop_id", "variety", "area_ha", "expected_yield"]
OP = ["cycle_id", "type_id", "date", "labour_hours", "labour_cost", "machine_cost", "operator", "weather", "notes"]
R = [
    VResource(model=Plot, endpoint=f"{M}/plots", module=M, label="Parcelles", fields=["id", "entity_id", *PL],
              writable=PL, filters={"tenure", "organic"}),
    VResource(model=Crop, endpoint=f"{M}/crops", module=M, label="Cultures",
              fields=["id", "entity_id", *REF, "family", "unit", "perennial"], writable=[*REF, "family", "unit",
                                                                                      "perennial"],
              filters={"family"}),
    VResource(model=Season, endpoint=f"{M}/seasons", module=M, label="Campagnes",
              fields=["id", "entity_id", "code", "name", "start", "end"], writable=["code", "name", "start", "end"],
              filters=set()),
    VResource(model=CropCycle, endpoint=f"{M}/cycles", module=M, label="Cycles culturaux", workflow=cycle_flow,
              validate=s.validate_cycle,
              fields=["id", "entity_id", *CY, "sown_on", "harvested_on", "status", "status_reason"], writable=CY,
              filters={"plot_id", "season_id", "crop_id", "status"},
              actions={"harvest": s.harvest, "margin": s.cycle_margin}, action_perms=("harvest_cropcycle",)),
    VResource(model=OperationType, endpoint=f"{M}/operation-types", module=M, label="Types d'intervention",
              fields=["id", "entity_id", *REF, "kind"], writable=[*REF, "kind"], filters={"kind"}),
    VResource(model=Operation, endpoint=f"{M}/operations", module=M, label="Interventions",
              fields=["id", "entity_id", *OP], writable=OP, filters={"cycle_id", "type_id"},
              actions={"add_input": s.add_input}),
    VResource(model=InputUse, endpoint=f"{M}/inputs", module=M, label="Intrants",
              fields=["id", "entity_id", "operation_id", "product_id", "quantity", "unit_cost", "preharvest_days",
                      "reentry_hours", "organic_allowed"], writable=[], filters={"operation_id", "product_id"}),
    VResource(model=HarvestLot, endpoint=f"{M}/lots", module=M, label="Lots de récolte",
              fields=["id", "entity_id", "number", "cycle_id", "date", "quantity", "grade", "moisture", "product_id",
                      "sold", "revenue"], writable=["grade", "moisture"], filters={"cycle_id", "number"},
              actions={"sell": s.sell_lot, "trace": s.traceability}, action_perms=("sell_harvestlot",)),
    VResource(model=LotSale, endpoint=f"{M}/lot-sales", module=M, label="Ventes de lots",
              fields=["id", "entity_id", "lot_id", "buyer_id", "quantity", "unit_price", "invoice_number"],
              writable=[], filters={"lot_id", "buyer_id"}),
]
urlpatterns = [u for r in R for u in r.urls()]

from . import dashboard  # noqa: E402,F401  (registers the indicators of /apps/farming)

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("farming", "operations", "cycles", "lots")
