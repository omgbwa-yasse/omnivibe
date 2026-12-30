from omni.vertical import VResource, side_menu

from .models import BallotVoter, OnlineBallot
from .services import validate_ballot
from .workflows import ballot_flow

M = "associations_elections"
W = ["election_id", "starts_at", "ends_at", "secret", "two_factor"]
R = [
    VResource(model=OnlineBallot, endpoint=f"{M}/ballots", module=M, label="Scrutins en ligne", group="Élections",
              fields=["id", "entity_id", *W, "electors", "turnout", "status", "status_reason"], writable=W,
              validate=validate_ballot, workflow=ballot_flow, filters={"election_id", "status"},
              association_filter="election__association_id", ordering="-starts_at"),
    VResource(model=BallotVoter, endpoint=f"{M}/voters", module=M, label="Émargements", group="Élections",
              fields=["id", "entity_id", "ballot_id", "member_id", "voted_at", "detail"], writable=[],
              filters={"ballot_id", "member_id"}, association_filter="ballot__election__association_id",
              ordering="-voted_at"),
]
side_menu(M, "ballots", "voters")
urlpatterns = [u for r in R for u in r.urls()]
