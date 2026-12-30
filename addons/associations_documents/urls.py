from omni.vertical import VResource, side_menu
from .models import AssociationDocument

M = "associations_documents"
R = [VResource(model=AssociationDocument, endpoint=f"{M}/documents", module=M, label="Documents associatifs",
               group="Documents", fields=["id","entity_id","association_id","section_id","kind","title","version","file","public","approved"],
               writable=["association_id","section_id","kind","title","version","public","approved"],
               filters={"association_id","section_id","kind","public","approved"}, ordering="-created_at")]
side_menu(M, "documents")
urlpatterns = [u for r in R for u in r.urls()]
