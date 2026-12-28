from omni.vertical import VResource
from .models import ForumTopic

M = "associations_forum"
R = [VResource(model=ForumTopic, endpoint=f"{M}/topics", module=M, label="Sujets du forum",
               group="Forum", fields=["id","entity_id","association_id","section_id","title","body","pinned","status"],
               writable=["association_id","section_id","title","body","pinned"],
               filters={"association_id","section_id","status","pinned"}, association_filter="association_id",
               ordering="-created_at")]
urlpatterns = [u for r in R for u in r.urls()]
