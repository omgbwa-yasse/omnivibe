from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit

from .models import MissionApplication, VolunteerMission


def seats_left(mission) -> int | None:
    """Places still free (None: no limit). Only accepted volunteers take a place."""
    if not mission.seats:
        return None
    return max(mission.seats - mission.applications.filter(status="accepted", archived_at__isnull=True).count(), 0)


def _open_mission(mission_id, member) -> VolunteerMission:
    mission = VolunteerMission.objects.select_for_update().filter(
        pk=mission_id, association_id=member.association_id, archived_at__isnull=True, status="open",
        starts_on__gte=timezone.localdate()).first()
    if mission is None:
        raise ValidationError(_("This mission is no longer open."))
    return mission


@transaction.atomic
def apply(*, mission_id: int, member, user) -> MissionApplication:
    mission = _open_mission(mission_id, member)
    if seats_left(mission) == 0:
        raise ValidationError(_("This mission is full."))
    row, created = MissionApplication.objects.get_or_create(
        mission=mission, member=member, defaults={"entity_id": mission.entity_id, "created_by": user})
    if row.status == "declined":
        raise ValidationError(_("Your application was declined."))
    if created or row.status == "withdrawn":
        row.status = "pending"
        row.save(update_fields=["status", "updated_at"])
        audit.log(actor=user, action="apply", obj=row)
    return row


@transaction.atomic
def withdraw(*, mission_id: int, member, user) -> MissionApplication:
    mission = _open_mission(mission_id, member)
    row = mission.applications.filter(member=member, status__in=("pending", "accepted")).first()
    if row is None:
        raise ValidationError(_("You have no application for this mission."))
    row.status = "withdrawn"
    row.save(update_fields=["status", "updated_at"])
    audit.log(actor=user, action="withdraw", obj=row)
    return row


def guard_accept(application, actor, data) -> None:
    mission = VolunteerMission.objects.select_for_update().get(pk=application.mission_id)
    if seats_left(mission) == 0:
        raise ValidationError(_("This mission is full."))
