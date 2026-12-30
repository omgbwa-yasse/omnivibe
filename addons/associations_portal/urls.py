from datetime import date

from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.urls import path
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from modules.associations.addons import addon_on
from omni.core.activation import is_enabled
from omni.core.permissions import has_perm
from omni.vertical import VResource, _error, side_menu

from . import manage, member_actions
from .models import ActivityRegistration, Area, MeetingReply, MemberRight, PortalAccount, PortalProfile
from .services import areas_of, own_areas, validate_account, validate_right

M = "associations_portal"
R = [VResource(model=PortalAccount, endpoint=f"{M}/accounts", module=M, label="Comptes adhérents",
               group="Portail", fields=["id","entity_id","member_id","user_id","email","status","last_login"],
               writable=["member_id","user_id","email"], filters={"member_id","status"},
               association_filter="member__association_id", ordering="member", validate=validate_account)]
PROFILE_W = ["code", "name", *Area.values, "can_delegate", "order", "is_active"]
R += [
    VResource(model=PortalProfile, endpoint=f"{M}/profiles", module=M, label="Profils", group="Accès",
              fields=["id", "entity_id", *PROFILE_W], writable=PROFILE_W, filters={"code"}, ordering="order"),
    VResource(model=MemberRight, endpoint=f"{M}/rights", module=M, label="Droits d'accès", group="Accès",
              fields=["id", "entity_id", "member_id", "profile_id", "valid_until"],
              writable=["member_id", "profile_id", "valid_until"], filters={"member_id", "profile_id"},
              association_filter="member__association_id", ordering="member", validate=validate_right),
    VResource(model=MeetingReply, endpoint=f"{M}/replies", module=M, label="Réponses aux réunions", group="Vie associative",
              fields=["id", "entity_id", "meeting_id", "member_id", "intention"], writable=[],
              filters={"meeting_id", "member_id", "intention"}, association_filter="member__association_id",
              ordering="-id"),
    VResource(model=ActivityRegistration, endpoint=f"{M}/registrations", module=M, label="Inscriptions aux activités",
              group="Vie associative", fields=["id", "entity_id", "activity_id", "member_id", "status"], writable=[],
              filters={"activity_id", "member_id", "status"}, association_filter="member__association_id",
              ordering="-id"),
]
side_menu(M, "accounts", "rights")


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
    ).select_related("member__association__type", "member__section").first()
    if account is None or not addon_on(M, account.member.association):
        return None, Response({"message": "No active member portal account was found."}, status=404)
    return account, None


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def create_forum_topic(request):
    account, error = _linked_account(request.user, request.data)
    if error:
        return error
    if not apps.is_installed("addons.associations_forum") or not addon_on("associations_forum", account.member.association):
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
        with transaction.atomic():                                # the number and the request go together
            validate_aid(aid)
            aid.save()
    except ValidationError as exc:
        return _error(exc)
    return Response({"id": aid.pk, "number": aid.number, "status": aid.status}, status=201)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def member_home(request):
    account_query = (
        PortalAccount.objects.filter(user=request.user, status=PortalAccount.Status.ACTIVE, archived_at__isnull=True)
        .select_related("member__association__type", "member__section__parent", "member__category", "member__contact")
        .order_by("member__association__name")
    )
    entity_id = request.query_params.get("entity")
    if entity_id:
        try:
            account_query = account_query.filter(entity_id=int(entity_id))
        except (TypeError, ValueError):
            return Response({"message": "A valid entity is required."}, status=400)

    accounts = [account for account in account_query if addon_on(M, account.member.association)]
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
        joined, registered = member_actions.registrations(member, activities)
        answers = member_actions.replies(member, meetings)
        topics = []
        if forum_model is not None and addon_on("associations_forum", account.member.association):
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
        if apps.is_installed("addons.associations_elections") and addon_on("associations_elections", account.member.association):
            from addons.associations_elections.models import OnlineBallot
            from addons.associations_elections.services import describe

            ballots = [
                describe(ballot, member)
                for ballot in OnlineBallot.objects.filter(
                    entity_id=account.entity_id,
                    election__association_id=member.association_id,
                    archived_at__isnull=True,
                )
                .exclude(status="cancelled")
                .exclude(election__status="cancelled")
                .select_related("election__organ", "election__meeting__organ")
                .order_by("-starts_at")[:10]
            ]
        missions = []
        if apps.is_installed("addons.associations_volunteers") and addon_on("associations_volunteers", account.member.association):
            from addons.associations_volunteers.models import MissionApplication
            from addons.associations_volunteers.services import seats_left

            mission_model = apps.get_model("omni_associations_volunteers", "VolunteerMission")
            applied = dict(
                MissionApplication.objects.filter(member=member).values_list("mission_id", "status")
            )
            missions = [
                {
                    "id": mission.pk,
                    "title": mission.title,
                    "place": mission.place,
                    "starts_on": mission.starts_on.isoformat(),
                    "ends_on": mission.ends_on.isoformat() if mission.ends_on else None,
                    "seats": mission.seats,
                    "seats_left": seats_left(mission),
                    "application": applied.get(mission.pk),
                }
                for mission in mission_model.objects.filter(
                    entity_id=account.entity_id,
                    association_id=member.association_id,
                    status="open",
                    starts_on__gte=today,
                ).order_by("starts_on")[:10]
            ]
        documents = []
        if apps.is_installed("addons.associations_documents") and addon_on("associations_documents", account.member.association):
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
                "management": {
                    "areas": sorted(areas_of(member)),
                    "can_delegate": member.status == "active" and bool(own_areas(member.pk)[1]),
                },
                "activities": [
                    {
                        "id": activity.pk,
                        "title": activity.title,
                        "start": activity.start.isoformat(),
                        "place": activity.place,
                        "registered": activity.pk in joined,
                        "registrations": registered.get(activity.pk, 0),
                    }
                    for activity in activities
                ],
                "meetings": [
                    {
                        "id": meeting.pk,
                        "title": meeting.title,
                        "starts_at": meeting.starts_at.isoformat(),
                        "place": meeting.place,
                        "reply": answers.get(meeting.pk),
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
                "forum_enabled": bool(forum_model is not None and addon_on("associations_forum", account.member.association)),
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


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def engage_due(request):
    account, error = _linked_account(request.user, request.data)
    if error:
        return error
    label = str(request.data.get("label", "")).strip() or "Cotisation périodique"
    amount = str(request.data.get("amount", "")).strip()
    due_date = str(request.data.get("due_date", "")).strip() or str(timezone.localdate())
    try:
        from decimal import Decimal
        amt = Decimal(amount)
        if amt <= 0:
            raise ValueError()
    except Exception:
        return Response({"message": "Enter a valid positive amount."}, status=400)
    due_model = apps.get_model("omni_associations", "DueLine")
    due = due_model.objects.create(
        entity_id=account.entity_id,
        association=account.member.association,
        member=account.member,
        label=label[:160],
        amount=amt,
        paid=Decimal("0"),
        balance=amt,
        due_date=due_date,
    )
    return Response({"id": due.pk, "label": due.label, "amount": str(due.amount)}, status=201)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def update_member_profile(request):
    account, error = _linked_account(request.user, request.data)
    if error:
        return error
    member = account.member
    contact = member.contact
    changed_contact = []
    for field in ("phone", "email"):
        if field in request.data and request.data[field] is not None:
            setattr(contact, field, str(request.data[field]).strip())
            changed_contact.append(field)
    if changed_contact:
        contact.save(update_fields=changed_contact)
    if "profession" in request.data and request.data["profession"] is not None:
        member.profession = str(request.data["profession"]).strip()
        member.save(update_fields=["profession"])
    return Response({"status": "updated"})


def _member_action(request, act, answer):
    """Run an action of the linked member; a refused rule answers 422 with its message."""
    account, error = _linked_account(request.user, request.data)
    if error:
        return error
    try:
        row = act(account, request.data)
    except ValidationError as exc:
        return _error(exc)
    return Response(answer(row), status=201)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def activity_participate(request):
    return _member_action(
        request,
        lambda account, data: member_actions.register_activity(
            account=account, activity_id=data.get("activity_id"), cancel=data.get("cancel") is True),
        lambda row: {"status": row.status, "activity_id": row.activity_id},
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def meeting_rsvp(request):
    return _member_action(
        request,
        lambda account, data: member_actions.reply_meeting(
            account=account, meeting_id=data.get("meeting_id"), intention=str(data.get("intention", ""))),
        lambda row: {"status": "recorded", "meeting_id": row.meeting_id, "intention": row.intention},
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def volunteer_apply(request):
    return _member_action(
        request,
        lambda account, data: member_actions.volunteer(
            account=account, mission_id=data.get("mission_id"), cancel=data.get("cancel") is True),
        lambda row: {"status": row.status, "mission_id": row.mission_id},
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def election_vote(request):
    return _member_action(
        request,
        lambda account, data: member_actions.vote(
            account=account, ballot_id=data.get("ballot_id"), choices=data.get("choices"), code=data.get("code", "")),
        lambda row: {"status": "voted", "ballot_id": row.ballot_id},
    )


urlpatterns = [u for r in R for u in r.urls()] + manage.urlpatterns
urlpatterns += [
    path(f"{M}/users", eligible_users),
    path(f"{M}/me", member_home),
    path(f"{M}/forum-topics", create_forum_topic),
    path(f"{M}/aids", submit_solidarity_request),
    path(f"{M}/dues/engage", engage_due),
    path(f"{M}/profile", update_member_profile),
    path(f"{M}/activities/participate", activity_participate),
    path(f"{M}/meetings/rsvp", meeting_rsvp),
    path(f"{M}/volunteers/apply", volunteer_apply),
    path(f"{M}/elections/vote", election_vote),
]
