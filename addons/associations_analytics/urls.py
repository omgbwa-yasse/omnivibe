from omni.vertical import VResource, side_menu
from .models import AssociationMetric

M = "associations_analytics"
R = [VResource(model=AssociationMetric, endpoint=f"{M}/metrics", module=M, label="Indicateurs associatifs",
               group="Pilotage", fields=["id","entity_id","association_id","period","member_count","dues_up_to_date","meeting_participation","solidarity_paid","project_spent"],
               writable=["association_id","period","member_count","dues_up_to_date","meeting_participation","solidarity_paid","project_spent"],
               filters={"association_id","period"}, ordering="-period")]
side_menu(M, "metrics")
urlpatterns = [u for r in R for u in r.urls()]
