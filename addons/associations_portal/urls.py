from django.apps import apps
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.urls import path
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from omni.core.activation import is_enabled
from omni.core.permissions import has_perm
from omni.vertical import VResource

from .models import PortalAccount
from .services import validate_account

M = "associations_portal"
R = [VResource(model=PortalAccount, endpoint=f"{M}/accounts", module=M, label="Comptes adhérents",
               group="Portail", fields=["id","entity_id","member_id","user_id","email","status","last_login"],
               writable=["member_id","user_id","email"], filters={"member_id","status"},
               association_filter="member__association_id", ordering="member", validate=validate_account)]


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def eligible_users(request):
    try:
        entity_id = int(request.query_params.get("entity", ""))
    except (TypeError, ValueError):
        return Response({"message": "A valid entity is required."}, status=400)
    if not any(
        has_perm(request.user, f"{M}.{verb}_portalaccount", entity_id=entity_id)
        for verb in ("add", "change")
    ):
        return Response({"message": "You do not have the right to link portal users."}, status=403)

    from modules.associations.models import Member

    emails = set(
        Member.objects.filter(entity_id=entity_id)
        .exclude(contact__email__isnull=True)
        .exclude(contact__email="")
        .values_list("contact__email", flat=True)
    )
    emails.update(
        PortalAccount.objects.filter(entity_id=entity_id)
        .exclude(email="")
        .values_list("email", flat=True)
    )
    users = get_user_model().objects.filter(is_active=True, email__in=emails).distinct()
    if q := request.query_params.get("q", "").strip():
        users = users.filter(
            Q(username__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(email__icontains=q)
        )
    users = users.order_by("first_name", "username")
    try:
        limit = int(request.query_params.get("limit", 100))
        offset = int(request.query_params.get("offset", 0))
    except (TypeError, ValueError):
        return Response({"message": "Limit and offset must be whole numbers."}, status=400)
    limit = min(max(limit, 1), 200)
    offset = max(offset, 0)
    data = [
        {"id": user.pk, "name": user.get_full_name() or user.get_username()}
        for user in users[offset : offset + limit]
    ]
    return Response({"data": data, "total": users.count(), "limit": limit, "offset": offset})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def member_home(request):
    account_query = (
        PortalAccount.objects.filter(user=request.user, status=PortalAccount.Status.ACTIVE, archived_at__isnull=True)
        .select_related("member__association", "member__section__parent", "member__category", "member__contact")
        .order_by("member__association__name")
    )
    entity_id = request.query_params.get("entity")
    if entity_id:
        try:
            account_query = account_query.filter(entity_id=int(entity_id))
        except (TypeError, ValueError):
            return Response({"message": "A valid entity is required."}, status=400)

    accounts = [account for account in account_query if is_enabled(M, account.entity_id)]
    today = timezone.localdate()
    forum_model = None
    if apps.is_installed("addons.associations_forum"):
        try:
            forum_model = apps.get_model("omni_associations_forum", "ForumTopic")
        except LookupError:
            forum_model = None

    result = []
    for account in accounts:
        member = account.member
        section_path = []
        section = member.section
        for _ in range(20):
            if section is None:
                break
            section_path.append(section.name)
            section = section.parent
        section_path.reverse()

        activities = list(
            member.association.activities.filter(start__gte=today, status__in=["planned", "running"])
            .order_by("start")[:5]
        )
        meetings = list(
            member.association.meetings.filter(starts_at__gte=timezone.now(), status__in=["planned", "convened"])
            .order_by("starts_at")[:5]
        )
        topics = []
        if forum_model is not None and is_enabled("associations_forum", account.entity_id):
            topics = list(
                forum_model.objects.filter(
                    entity_id=account.entity_id,
                    association_id=member.association_id,
                    status="open",
                )
                .order_by("-pinned", "-created_at")[:5]
            )
        result.append(
            {
                "association": {
                    "id": member.association_id,
                    "name": member.association.name,
                    "acronym": member.association.acronym,
                    "purpose": member.association.purpose,
                },
                "membership": {
                    "id": member.pk,
                    "number": member.number,
                    "status": member.get_status_display(),
                    "category": member.category.name,
                    "section": " › ".join(section_path),
                    "admitted_on": member.admitted_on.isoformat() if member.admitted_on else None,
                },
                "activities": [
                    {
                        "id": activity.pk,
                        "title": activity.title,
                        "start": activity.start.isoformat(),
                        "place": activity.place,
                    }
                    for activity in activities
                ],
                "meetings": [
                    {
                        "id": meeting.pk,
                        "title": meeting.title,
                        "starts_at": meeting.starts_at.isoformat(),
                        "place": meeting.place,
                    }
                    for meeting in meetings
                ],
                "forum_topics": [
                    {
                        "id": topic.pk,
                        "title": topic.title,
                        "body": topic.body,
                        "created_at": topic.created_at.isoformat(),
                    }
                    for topic in topics
                ],
                "forum_enabled": bool(forum_model is not None and is_enabled("associations_forum", account.entity_id)),
            }
        )
        account.last_login = timezone.now()
        account.save(update_fields=["last_login", "updated_at"])

    return Response({"accounts": result})


urlpatterns = [u for r in R for u in r.urls()]
urlpatterns += [path(f"{M}/users", eligible_users), path(f"{M}/me", member_home)]
