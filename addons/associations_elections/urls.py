from omni.vertical import VResource
from .models import OnlineBallot
from .services import validate_ballot

M = "associations_elections"
R = [VResource(model=OnlineBallot, endpoint=f"{M}/ballots", module=M, label="Scrutins en ligne",
               group="Élections", fields=["id","entity_id","election_id","starts_at","ends_at","secret","two_factor","status"],
               writable=["election_id","starts_at","ends_at","secret","two_factor"],
               validate=validate_ballot, filters={"election_id","status"},
               association_filter="election__association_id", ordering="-starts_at")]
urlpatterns = [u for r in R for u in r.urls()]
