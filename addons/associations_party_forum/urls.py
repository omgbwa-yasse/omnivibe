from django.core.exceptions import ValidationError
from django.urls import path
from rest_framework.decorators import api_view
from rest_framework.response import Response

from modules.associations.models import Association

from .models import PartyForumTopic
from .services import create_topic, post_topic


@api_view(["GET"])
def topics(request):
    entity = int(request.query_params["entity"])
    rows = PartyForumTopic.objects.filter(entity_id=entity).select_related("association", "representation", "channel")
    party = request.query_params.get("party")
    if party:
        rows = rows.filter(association_id=party)
    return Response([
        {
            "id": r.pk,
            "title": r.title,
            "description": r.description,
            "status": r.status,
            "pinned": r.pinned,
            "party": r.association.name,
            "representation": r.representation.name if r.representation_id else None,
            "channel_id": r.channel_id,
        }
        for r in rows[:200]
    ])


@api_view(["POST"])
def create_topic_view(request):
    entity = int(request.data["entity"])
    party = Association.objects.filter(pk=int(request.data["party"]), entity_id=entity).first()
    if party is None:
        raise ValidationError({"party": ["Parti introuvable."]})
    representation = None
    if request.data.get("representation"):
        from addons.associations_party.models import PartyRepresentation
        representation = PartyRepresentation.objects.filter(
            pk=int(request.data["representation"]),
            association=party,
        ).first()
    topic = create_topic(
        actor=request.user,
        entity_id=entity,
        party=party,
        representation=representation,
        title=str(request.data.get("title", "")),
        body=str(request.data.get("body", "")),
    )
    return Response({"id": topic.pk, "channel_id": topic.channel_id}, status=201)


@api_view(["GET", "POST"])
def topic_messages(request, pk):
    topic = PartyForumTopic.objects.filter(pk=pk).select_related("channel").first()
    if topic is None:
        return Response({"message": "Sujet introuvable."}, status=404)
    if request.method == "POST":
        message = post_topic(
            actor=request.user,
            topic=topic,
            body=str(request.data.get("body", "")),
            parent_id=request.data.get("parent_id"),
        )
        return Response({"id": message.pk, "body": message.body, "author_id": message.author_id}, status=201)
    messages = topic.channel.messages.filter(deleted_at__isnull=True, hidden_at__isnull=True).order_by("id")
    return Response([
        {
            "id": m.pk,
            "body": m.body,
            "author_id": m.author_id,
            "parent_id": m.parent_id,
            "created_at": m.created_at,
        }
        for m in messages[:500]
    ])


urlpatterns = [
    path("associations_party_forum/topics", topics),
    path("associations_party_forum/topics/create", create_topic_view),
    path("associations_party_forum/topics/<int:pk>/messages", topic_messages),
]
