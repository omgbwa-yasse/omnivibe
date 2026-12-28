"""Rules of the volunteers add-on (RG01–RG04)."""

from __future__ import annotations

from django.utils.translation import gettext as _

from omni.vertical import require

from .models import Assignment, Position, Qualification, Swap, Unavailability


def _can_serve(member, position, service, exclude=None) -> None:
    """RG01 qualified for the position; RG02 not unavailable that day; RG03 one position per service."""
    require(Qualification.objects.filter(member=member, position=position).exists(), "RG01",
            _("This person is not qualified for the position."), "member")
    require(not Unavailability.objects.filter(member=member, start__lte=service.date, end__gte=service.date).exists(),
            "RG02", _("This person said he is unavailable that day."), "member")
    taken = Assignment.objects.filter(service=service, member=member).exclude(status="declined")
    if exclude:
        taken = taken.exclude(pk=exclude)
    require(not taken.exists(), "RG03", _("This person already serves at this service."), "member")


def validate_assignment(a: Assignment) -> None:
    if not a.pk:
        _can_serve(a.member, a.position, a.service)


def validate_unavailability(u: Unavailability) -> None:
    require(u.end >= u.start, "RG02", _("The end is before the start."), "end")


def validate_swap(sw: Swap) -> None:
    a = sw.assignment
    require(a.status in ("planned", "confirmed"), "RG04", _("This turn cannot be swapped any more."))
    _can_serve(sw.replacement, a.position, a.service, exclude=a.pk)


def effect_accept_swap(sw: Swap, actor, data) -> None:
    """RG04 the replacement takes the turn, confirmed."""
    Assignment.objects.filter(pk=sw.assignment_id).update(member=sw.replacement, status="confirmed")


def staffing(service, actor=None, data=None) -> list[dict]:
    """R01 for a service: people needed and planned per position (gaps in red on the screen)."""
    out = []
    for p in Position.objects.filter(entity_id=service.entity_id, is_active=True):
        n = Assignment.objects.filter(service=service, position=p).exclude(status__in=("declined", "absent")).count()
        out.append({"position": p.name, "needed": p.needed, "planned": n, "missing": max(p.needed - n, 0)})
    return out
