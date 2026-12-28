from omni.vertical import VResource
from .models import PortalAccount

M = "associations_portal"
R = [VResource(model=PortalAccount, endpoint=f"{M}/accounts", module=M, label="Comptes adhérents",
               group="Portail", fields=["id","entity_id","member_id","email","status","last_login"],
               writable=["member_id","email"], filters={"member_id","status"},
               association_filter="member__association_id", ordering="member")]
urlpatterns = [u for r in R for u in r.urls()]
