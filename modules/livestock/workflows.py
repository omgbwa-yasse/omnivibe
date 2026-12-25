from omni.vertical import T, Workflow, declare

from .models import Animal, Breeding

M = "livestock"
declare(M, ["livestock.batch.mortality_alert"])
animal_flow = Workflow(Animal, M, {
    "die": T(("alive",), "dead", "change_animal", "livestock.animal.dead", reason=True),
})
breeding_flow = Workflow(Breeding, M, {
    "confirm": T(("served",), "pregnant", "change_breeding"),
    "empty": T(("served",), "empty", "change_breeding"),
    "lose": T(("pregnant",), "lost", "change_breeding", reason=True),
})
