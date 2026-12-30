from omni.vertical import VResource, side_menu

from .models import AssociationTask
from .services import validate_link

M = "associations_tasks"
R = [
    VResource(
        model=AssociationTask,
        endpoint=f"{M}/links",
        module=M,
        label="Tâches associatives",
        group="Tâches",
        fields=["id", "entity_id", "association_id", "section_id", "task_id", "role", "notes"],
        writable=["association_id", "section_id", "task_id", "role", "notes"],
        validate=validate_link,
        filters={"association_id", "section_id", "task_id"},
        ordering="task",
    )
]
side_menu(M, "links")
urlpatterns = [u for r in R for u in r.urls()]
