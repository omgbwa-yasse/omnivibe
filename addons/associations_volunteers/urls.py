from omni.vertical import VResource, side_menu

from .models import MissionApplication, Volunteer, VolunteerMission
from .workflows import application_flow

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
    VResource(model=MissionApplication, endpoint=f"{M}/applications", module=M, label="Candidatures aux missions",
              group="Bénévolat", fields=["id", "entity_id", "mission_id", "member_id", "status", "status_reason"],
              writable=[], workflow=application_flow, filters={"mission_id", "member_id", "status"},
              association_filter="mission__association_id", ordering="-id", in_menu=True),
]
side_menu(M, "missions", "applications", "volunteers", counts={"applications": "status=pending"})
urlpatterns = [u for r in R for u in r.urls()]
