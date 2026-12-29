from datetime import date

from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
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


def _linked_account(user, data):
    try:
        member_id = int(data.get("member_id", ""))
    except (TypeError, ValueError):
        return None, Response({"message": "A valid member is required."}, status=400)
    account = PortalAccount.objects.filter(
        user=user,
        member_id=member_id,
        status=PortalAccount.Status.ACTIVE,
        archived_at__isnull=True,
    ).select_related("member__association", "member__section").first()
    if account is None or not is_enabled(M, account.entity_id):
        return None, Response({"message": "No active member portal account was found."}, status=404)
    return account, None


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def create_forum_topic(request):
    account, error = _linked_account(request.user, request.data)
    if error:
        return error
    if not apps.is_installed("addons.associations_forum") or not is_enabled(
        "associations_forum", account.entity_id
    ):
        return Response({"message": "The association forum is not enabled."}, status=404)
    title = str(request.data.get("title", "")).strip()
    body = str(request.data.get("body", "")).strip()
    if not title or len(title) > 200:
        return Response({"message": "Enter a topic title of at most 200 characters."}, status=400)
    topic_model = apps.get_model("omni_associations_forum", "ForumTopic")
    topic = topic_model.objects.create(
        entity_id=account.entity_id,
        association=account.member.association,
        section=account.member.section,
        title=title,
        body=body,
        status="open",
        created_by=request.user,
    )
    return Response({"id": topic.pk, "title": topic.title}, status=201)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def submit_solidarity_request(request):
    account, error = _linked_account(request.user, request.data)
    if error:
        return error
    if not is_enabled("associations", account.entity_id):
        return Response({"message": "Associations are not enabled."}, status=404)
    from modules.associations.models import AidKind, SolidarityRequest
    from modules.associations.services import validate_aid

    try:
        kind_id = int(request.data.get("kind_id", ""))
        event_date = date.fromisoformat(str(request.data.get("event_date", "")))
    except (TypeError, ValueError):
        return Response({"message": "Select an aid type and a valid event date."}, status=400)
    kind = AidKind.objects.filter(entity_id=account.entity_id, pk=kind_id).first()
    if kind is None:
        return Response({"message": "The selected aid type is not available."}, status=400)
    aid = SolidarityRequest(
        entity_id=account.entity_id,
        member=account.member,
        kind=kind,
        event_date=event_date,
        beneficiary=str(request.data.get("beneficiary", "")).strip()[:150],
        description=str(request.data.get("description", "")).strip(),
        created_by=request.user,
    )
    try:
        validate_aid(aid)
    except ValidationError as exc:
        errors = exc.message_dict if hasattr(exc, "message_dict") else {"__all__": exc.messages}
        return Response({"message": "The request could not be submitted.", "errors": errors}, status=400)
    aid.save()
    return Response({"id": aid.pk, "number": aid.number, "status": aid.status}, status=201)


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
        now = timezone.now()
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
        dues = [
            {
                "id": line.pk,
                "label": line.call.label,
                "amount": str(line.amount),
                "paid": str(line.paid),
                "balance": str(line.balance),
                "due_date": line.due_date.isoformat(),
            }
            for line in member.dues.filter(status="open", call__status="issued")
            .select_related("call")
            .order_by("due_date")[:10]
        ]
        aid_requests = []
        aid_kinds = []
        if apps.is_installed("modules.associations"):
            from modules.associations.models import AidKind, SolidarityRequest

            aid_requests = [
                {
                    "id": aid.pk,
                    "number": aid.number,
                    "kind": aid.kind.name,
                    "event_date": aid.event_date.isoformat(),
                    "status": aid.get_status_display(),
                    "amount_granted": str(aid.amount_granted),
                }
                for aid in SolidarityRequest.objects.filter(entity_id=account.entity_id, member=member)
                .select_related("kind")
                .order_by("-event_date")[:10]
            ]
            aid_kinds = [
                {"id": kind.pk, "name": kind.name}
                for kind in AidKind.objects.filter(entity_id=account.entity_id, is_active=True).order_by("order", "name")
            ]
        ballots = []
        if apps.is_installed("addons.associations_elections") and is_enabled(
            "associations_elections", account.entity_id
        ):
            ballot_model = apps.get_model("omni_associations_elections", "OnlineBallot")
            ballots = [
                {
                    "id": ballot.pk,
                    "title": ballot.election.title,
                    "starts_at": ballot.starts_at.isoformat(),
                    "ends_at": ballot.ends_at.isoformat(),
                    "status": ballot.status,
                    "election_status": ballot.election.status,
                }
                for ballot in ballot_model.objects.filter(
                    entity_id=account.entity_id,
                    election__association_id=member.association_id,
                    status="open",
                    ends_at__gte=now,
                )
                .select_related("election")
                .order_by("starts_at")[:10]
            ]
        missions = []
        if apps.is_installed("addons.associations_volunteers") and is_enabled(
            "associations_volunteers", account.entity_id
        ):
            mission_model = apps.get_model("omni_associations_volunteers", "VolunteerMission")
            missions = [
                {
                    "id": mission.pk,
                    "title": mission.title,
                    "place": mission.place,
                    "starts_on": mission.starts_on.isoformat(),
                    "ends_on": mission.ends_on.isoformat() if mission.ends_on else None,
                    "seats": mission.seats,
                }
                for mission in mission_model.objects.filter(
                    entity_id=account.entity_id,
                    association_id=member.association_id,
                    status="open",
                    starts_on__gte=today,
                ).order_by("starts_on")[:10]
            ]
        documents = []
        if apps.is_installed("addons.associations_documents") and is_enabled(
            "associations_documents", account.entity_id
        ):
            document_model = apps.get_model("omni_associations_documents", "AssociationDocument")
            documents = [
                {
                    "id": document.pk,
                    "title": document.title,
                    "kind": document.get_kind_display(),
                    "version": document.version,
                    "url": document.file.url if document.file else "",
                }
                for document in document_model.objects.filter(
                    entity_id=account.entity_id,
                    association_id=member.association_id,
                    public=True,
                    approved=True,
                ).order_by("-created_at")[:10]
            ]
        cards = []
        if apps.is_installed("addons.member_cards") and is_enabled("member_cards", account.entity_id):
            card_model = apps.get_model("omni_member_cards", "Card")
            cards = [
                {
                    "id": card.pk,
                    "number": card.number,
                    "issued_on": card.issued_on.isoformat(),
                    "valid_until": card.valid_until.isoformat() if card.valid_until else None,
                    "status": card.status,
                    "verify_url": f"/api/v1/member_cards/verify/{card.token}",
                }
                for card in card_model.objects.filter(
                    entity_id=account.entity_id,
                    source="associations",
                    record_ref=str(member.pk),
                    status="issued",
                )
                .select_related("template")
                .order_by("-issued_on")[:1]
            ]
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
                "dues": dues,
                "elections": ballots,
                "solidarity_requests": aid_requests,
                "aid_kinds": aid_kinds,
                "volunteer_missions": missions,
                "documents": documents,
                "cards": cards,
            }
        )
        account.last_login = timezone.now()
        account.save(update_fields=["last_login", "updated_at"])

    return Response({"accounts": result})


urlpatterns = [u for r in R for u in r.urls()]
urlpatterns += [
    path(f"{M}/users", eligible_users),
    path(f"{M}/me", member_home),
    path(f"{M}/forum-topics", create_forum_topic),
    path(f"{M}/aids", submit_solidarity_request),
]
