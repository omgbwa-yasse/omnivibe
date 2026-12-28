from omni.vertical import VResource

from . import services as s
from .models import Animal, Batch, Breeding, Feeding, Mortality, Sale, Species, Treatment, Weighing
from .workflows import animal_flow, breeding_flow

M = "livestock"
REF = ["code", "name", "order", "is_active"]
AN = ["tag", "species_id", "breed", "sex", "born_on", "mother_id", "father_id", "origin", "pen"]
BA = ["code", "species_id", "placed_on", "initial_count", "chick_cost", "house"]
TR = ["animal_id", "batch_id", "date", "kind", "product_id", "product_name", "dose", "vet", "meat_withdrawal_days",
      "milk_withdrawal_days", "egg_withdrawal_days"]


def _sell(obj, actor, data):
    key = "animal_id" if isinstance(obj, Animal) else "batch_id"
    return s.sell(entity_id=obj.entity_id, actor=actor, data={**data, key: obj.pk})


R = [
    VResource(model=Species, endpoint=f"{M}/species", module=M, label="Espèces",
              fields=["id", "entity_id", *REF, "gestation_days", "managed_as"],
              writable=[*REF, "gestation_days", "managed_as"], filters={"managed_as"}),
    VResource(model=Animal, endpoint=f"{M}/animals", module=M, label="Animaux", workflow=animal_flow,
              validate=s.validate_animal, fields=["id", "entity_id", *AN, "status", "status_reason"], writable=AN,
              filters={"species_id", "sex", "status", "pen", "tag"},
              actions={"sell": _sell, "gain": s.daily_gain}, action_perms=("add_sale",)),
    VResource(model=Batch, endpoint=f"{M}/batches", module=M, label="Bandes", validate=s.validate_batch,
              fields=["id", "entity_id", *BA, "count", "status"], writable=BA, filters={"species_id", "status"},
              actions={"feed": s.feed, "mortality": s.record_mortality, "sell": _sell,
                       "performance": s.batch_performance}, action_perms=("add_feeding", "add_sale")),
    VResource(model=Weighing, endpoint=f"{M}/weighings", module=M, label="Pesées",
              fields=["id", "entity_id", "animal_id", "batch_id", "date", "weight_kg"],
              writable=["animal_id", "batch_id", "date", "weight_kg"], filters={"animal_id", "batch_id"}),
    VResource(model=Treatment, endpoint=f"{M}/treatments", module=M, label="Registre sanitaire",
              validate=s.validate_treatment, fields=["id", "entity_id", *TR], writable=TR,
              filters={"animal_id", "batch_id", "kind"}),
    VResource(model=Breeding, endpoint=f"{M}/breedings", module=M, label="Reproduction", workflow=breeding_flow,
              validate=s.validate_breeding,
              fields=["id", "entity_id", "female_id", "male_id", "method", "served_on", "expected_on", "born_count",
                      "status"], writable=["female_id", "male_id", "method", "served_on"],
              filters={"female_id", "status"}, actions={"birth": s.record_birth}),
    VResource(model=Feeding, endpoint=f"{M}/feedings", module=M, label="Alimentation",
              fields=["id", "entity_id", "batch_id", "pen", "date", "product_id", "quantity_kg", "cost"], writable=[],
              filters={"batch_id"}),
    VResource(model=Mortality, endpoint=f"{M}/mortalities", module=M, label="Mortalités",
              fields=["id", "entity_id", "batch_id", "date", "count", "cause"], writable=[], filters={"batch_id"}),
    VResource(model=Sale, endpoint=f"{M}/sales", module=M, label="Ventes",
              fields=["id", "entity_id", "buyer_id", "date", "animal_id", "batch_id", "count", "weight_kg", "amount",
                      "slaughter", "invoice_number"], writable=[], filters={"batch_id", "animal_id"}),
]
urlpatterns = [u for r in R for u in r.urls()]

from . import dashboard  # noqa: E402,F401  (registers the indicators of /apps/livestock)

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("livestock", "animals", "batches", "treatments")
