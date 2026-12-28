from omni.vertical import VResource, side_menu

from . import services as s
from .models import Campaign, FieldContact, Outing, Team, TeamMember, Zone
from .workflows import campaign_flow, contact_flow, outing_flow

M = "church_evangelism"
B = ["id", "entity_id"]
G = "Évangélisation"
FC = ["outing_id", "name", "phone", "area", "interest", "consent", "notes"]
R = [
    VResource(model=Campaign, endpoint=f"{M}/campaigns", module=M, label="Campagnes", group=G, workflow=campaign_flow,
              validate=s.validate_campaign,
              fields=B + ["code", "name", "start", "end", "goal_contacts", "theme", "status"],
              writable=["code", "name", "start", "end", "goal_contacts", "theme"], filters=set(), ordering="-start",
              actions={"report": s.campaign_report}),
    VResource(model=Zone, endpoint=f"{M}/zones", module=M, label="Zones", fields=B + ["campaign_id", "name", "area"],
              writable=["campaign_id", "name", "area"], filters=set()),
    VResource(model=Team, endpoint=f"{M}/teams", module=M, label="Équipes",
              fields=B + ["campaign_id", "name", "leader_id"], writable=["campaign_id", "name", "leader_id"],
              filters=set()),
    VResource(model=TeamMember, endpoint=f"{M}/team-members", module=M, label="Équipiers",
              fields=B + ["team_id", "member_id"], writable=["team_id", "member_id"], filters=set()),
    VResource(model=Outing, endpoint=f"{M}/outings", module=M, label="Sorties", group=G, workflow=outing_flow,
              validate=s.validate_outing,
              fields=B + ["team_id", "zone_id", "date", "hours", "tracts", "report", "status"],
              writable=["team_id", "zone_id", "date", "hours", "tracts", "report"], filters=set(), ordering="-date",
              calendar="date"),
    VResource(model=FieldContact, endpoint=f"{M}/contacts", module=M, label="Personnes rencontrées", group=G,
              workflow=contact_flow, validate=s.validate_contact, fields=B + FC + ["member_ref", "status"],
              writable=FC, filters={"interest"}, actions={"to_visitor": s.to_visitor},
              action_states={"to_visitor": ["new", "followed"]}),
]
urlpatterns = [u for r in R for u in r.urls()]

from . import dashboard  # noqa: E402,F401

side_menu(M, "contacts", "outings", "campaigns")
