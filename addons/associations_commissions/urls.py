from omni.vertical import VResource, side_menu
from .models import Commission, CommissionMember

M = "associations_commissions"
R = [
    VResource(model=Commission, endpoint=f"{M}/commissions", module=M, label="Commissions",
              group="Gouvernance", fields=["id","entity_id","association_id","section_id","name","mandate","starts_on","ends_on","active"],
              writable=["association_id","section_id","name","mandate","starts_on","ends_on","active"],
              filters={"association_id","section_id","active"}, ordering="name"),
    VResource(model=CommissionMember, endpoint=f"{M}/members", module=M, label="Membres des commissions",
              group="Gouvernance", fields=["id","entity_id","commission_id","member_id","role","active"],
              writable=["commission_id","member_id","role","active"],
              filters={"commission_id","member_id","active"}, association_filter="commission__association_id",
              ordering="commission"),
]
side_menu(M, "commissions", "members")
urlpatterns = [u for r in R for u in r.urls()]
