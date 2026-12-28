from omni.vertical import VResource
from .models import Volunteer, VolunteerMission

M = "associations_volunteers"
R = [
    VResource(model=Volunteer, endpoint=f"{M}/volunteers", module=M, label="Bénévoles",
              group="Bénévolat", fields=["id","entity_id","member_id","skills","availability","active"],
              writable=["member_id","skills","availability","active"],
              filters={"member_id","active"}, association_filter="member__association_id", ordering="member"),
    VResource(model=VolunteerMission, endpoint=f"{M}/missions", module=M, label="Missions bénévoles",
              group="Bénévolat", fields=["id","entity_id","association_id","title","place","starts_on","ends_on","seats","status"],
              writable=["association_id","title","place","starts_on","ends_on","seats"],
              filters={"association_id","status"}, ordering="-starts_on"),
]
urlpatterns = [u for r in R for u in r.urls()]
