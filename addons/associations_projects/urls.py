from omni.vertical import VResource, side_menu

from .models import AssociationProject
from .services import validate_link

M = "associations_projects"
R = [
    VResource(
        model=AssociationProject,
        endpoint=f"{M}/links",
        module=M,
        label="Projets associatifs",
        group="Projets",
        fields=["id", "entity_id", "association_id", "section_id", "project_id", "role", "notes"],
        writable=["association_id", "section_id", "project_id", "role", "notes"],
        validate=validate_link,
        filters={"association_id", "section_id", "project_id"},
        ordering="project",
    )
]
side_menu(M, "links")
urlpatterns = [u for r in R for u in r.urls()]
