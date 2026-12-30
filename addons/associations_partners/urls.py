from omni.vertical import VResource, side_menu
from .models import Partner

M = "associations_partners"
R = [VResource(model=Partner, endpoint=f"{M}/partners", module=M, label="Partenaires et sponsors",
               group="Partenariats", fields=["id","entity_id","association_id","contact_id","kind","commitment","contribution","active"],
               writable=["association_id","contact_id","kind","commitment","contribution","active"],
               filters={"association_id","contact_id","kind","active"}, ordering="contact")]
side_menu(M, "partners")
urlpatterns = [u for r in R for u in r.urls()]
