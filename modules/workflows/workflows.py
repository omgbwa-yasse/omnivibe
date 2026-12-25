"""Life cycles of module 16 (docs/05-etats.md). Step tasks are decided by the services (RG06–RG11)."""

from omni.vertical import T, Workflow, declare

from . import services as s
from .models import WorkflowDefinition, WorkflowInstance

M = "workflows"
P = "workflows."
declare(M, [P + "step.activated", P + "step.decided", P + "step.signed", P + "step.reminder", P + "step.overdue",
            P + "instance.approved", P + "instance.rejected"])

definition_flow = Workflow(WorkflowDefinition, M, {
    "publish": T(("draft",), "published", "manage_definition", P + "definition.published", "published_at"),
    "retire": T(("published",), "retired", "manage_definition", P + "definition.retired", "retired_at", reason=True),
}, guards={"publish": s.guard_publish}, effects={"publish": s.effect_publish})

instance_flow = Workflow(WorkflowInstance, M, {
    "submit": T(("draft",), "in_progress", "submit", P + "instance.submitted", "submitted_at"),
    "cancel": T(("draft", "in_progress"), "cancelled", "cancel", P + "instance.cancelled", reason=True),
}, guards={"submit": s.guard_submit, "cancel": s.guard_cancel},
    effects={"submit": s.effect_submit, "cancel": s.effect_cancel})
