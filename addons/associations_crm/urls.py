from omni.vertical import VResource, side_menu
from .models import MemberInteraction

M = "associations_crm"
R = [VResource(model=MemberInteraction, endpoint=f"{M}/interactions", module=M, label="Interactions adhérents",
               group="CRM", fields=["id","entity_id","member_id","kind","subject","note","outcome","next_action_on","created_at"],
               writable=["member_id","kind","subject","note","outcome","next_action_on"],
               filters={"member_id","kind","outcome"}, association_filter="member__association_id",
               ordering="-created_at")]
side_menu(M, "interactions")
urlpatterns = [u for r in R for u in r.urls()]
