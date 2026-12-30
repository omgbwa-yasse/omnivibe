from omni.vertical import VResource, side_menu
from .models import MobileRegistration

M = "associations_mobile"
R = [VResource(model=MobileRegistration, endpoint=f"{M}/registrations", module=M, label="Enregistrements mobiles",
               group="Application mobile", fields=["id","entity_id","member_id","platform","push_token","enabled","last_seen"],
               writable=["member_id","platform","push_token","enabled"],
               filters={"member_id","platform","enabled"}, association_filter="member__association_id",
               ordering="member")]
side_menu(M, "registrations")
urlpatterns = [u for r in R for u in r.urls()]
