from omni.vertical import T, Workflow, declare

from . import services as s
from .models import Blast

M = "mining"
declare(M, ["mining.environment.exceedance"])
blast_flow = Workflow(Blast, M, {
    "fire": T(("planned",), "fired", "fire_blast", "mining.blast.fired"),
    "reconcile": T(("fired",), "reconciled", "reconcile_blast", "mining.blast.reconciled"),
}, guards={"fire": s.guard_fire, "reconcile": s.guard_reconcile})
