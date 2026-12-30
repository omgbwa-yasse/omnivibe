from django.urls import path

from omni.vertical import VResource, side_menu

from .member_api import replies
from .models import ForumMessage, ForumTopic

M = "associations_forum"
R = [VResource(model=ForumTopic, endpoint=f"{M}/topics", module=M, label="Sujets du forum",
               group="Forum", fields=["id","entity_id","association_id","section_id","title","body","pinned","status"],
               writable=["association_id","section_id","title","body","pinned"],
               filters={"association_id","section_id","status","pinned"}, association_filter="association_id",
               ordering="-created_at"),
     VResource(model=ForumMessage, endpoint=f"{M}/messages", module=M, label="Messages du forum",
               group="Forum", fields=["id", "entity_id", "topic_id", "member_id", "body", "created_at"], writable=[],
               filters={"topic_id", "member_id"}, association_filter="topic__association_id",
               ordering="-created_at")]
# Before the generic `topics/<pk>/<action>`.
side_menu(M, "topics", "messages")
urlpatterns = [path(f"{M}/topics/<int:topic_id>/replies", replies)] + [u for r in R for u in r.urls()]
