"""R — indicators of the module dashboard (/apps/workflows)."""

from django.utils import timezone

from omni.vertical import Kpi, dashboard, link_kpis, live

from .models import StepTask, TriggerRun, WorkflowDefinition, WorkflowInstance

M = "workflows"

dashboard(
    M,
    Kpi("in_progress", "Demandes en cours", lambda e: live(WorkflowInstance, e, status="in_progress").count()),
    Kpi("waiting", "Étapes en attente", lambda e: live(StepTask, e, status="pending").count()),
    Kpi("late", "Étapes en retard", lambda e: live(StepTask, e, status="pending",
                                                     due_on__lt=timezone.localdate()).count(), tone="warn"),
    Kpi("approved", "Demandes approuvées", lambda e: live(WorkflowInstance, e, status="approved").count(),
        tone="good"),
    Kpi("circuits", "Circuits publiés", lambda e: live(WorkflowDefinition, e, status="published").count()),
    Kpi("trigger_failures", "Déclencheurs en échec", lambda e: live(TriggerRun, e, status="failed").count(),
        tone="warn"),
)

link_kpis(M, {
    "in_progress": "instances?state=in_progress",
    "waiting": "tasks?state=pending",
    "approved": "instances?state=approved",
    "circuits": "definitions?state=published",
    "trigger_failures": "trigger-runs?state=failed",
})
