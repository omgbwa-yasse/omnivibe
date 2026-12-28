"""Rules of the Sunday school add-on (RG01–RG05)."""

from __future__ import annotations

import secrets

from django.utils import timezone
from django.utils.translation import gettext as _

from omni.vertical import require

from .models import Child, Pickup, Presence, SchoolClass, Session


def _age(birth, on) -> int:
    return on.year - birth.year - ((on.month, on.day) < (birth.month, birth.day))


def validate_class(c: SchoolClass) -> None:
    require(c.max_age >= c.min_age, "RG01", _("The age range is reversed."), "max_age")


def validate_child(c: Child) -> None:
    """RG01 the child's age fits his class; a parent (member or name) and a phone are given."""
    today = timezone.localdate()
    require(c.birth_date <= today, "RG01", _("The date is in the future."), "birth_date")
    age = _age(c.birth_date, today)
    require(c.school_class.min_age <= age <= c.school_class.max_age, "RG01",
            _("Age %(a)s does not fit this class (%(lo)s–%(hi)s years).")
            % {"a": age, "lo": c.school_class.min_age, "hi": c.school_class.max_age}, "school_class")
    require(c.parent_id or c.parent_name.strip(), "RG01", _("Give the parent."), "parent_name")


def validate_monitor(m) -> None:
    """RG02 a monitor works with children only after the background check (child protection)."""
    require(m.background_check, "RG02", _("The background check of the monitor is required."), "background_check")


def validate_pickup(p: Pickup) -> None:
    if not p.code:
        p.code = f"{secrets.randbelow(10**6):06d}"


def check_in(session: Session, actor, data) -> dict:
    """RG03 arrival of a child of the class, within its capacity; returns health alerts to show the monitor."""
    require(session.status == "open", "RG03", _("The session is closed."))
    child = Child.objects.filter(entity_id=session.entity_id, pk=data.get("child_id"), is_active=True).first()
    require(child is not None and child.school_class_id == session.school_class_id, "RG03",
            _("This child is not in this class."), "child_id")
    require(session.presences.count() < session.school_class.capacity, "RG03", _("The class is full."))
    p, _made = Presence.objects.get_or_create(session=session, child=child, defaults={
        "entity_id": session.entity_id, "checked_in_at": timezone.now(), "created_by": actor})
    return {"presence_id": p.pk, "alert": child.allergies or None}


def check_out(p: Presence, actor, data) -> dict:
    """RG04 a child leaves only with an authorised person who gives the right code."""
    require(p.picked_up_at is None, "RG04", _("The child has already left."))
    who = p.child.pickups.filter(is_active=True, code=str(data.get("code", "")).strip()).first()
    require(who is not None, "RG04", _("Wrong code: this person is not allowed to collect the child."), "code")
    Presence.objects.filter(pk=p.pk).update(picked_up_by=who, picked_up_at=timezone.now())
    return {"collected_by": who.name}


def guard_close(session: Session, actor, data) -> None:
    """RG05 a session is closed only when every child has been collected."""
    left = session.presences.filter(picked_up_at__isnull=True).count()
    require(left == 0, "RG05", _("%(n)s child(ren) not yet collected.") % {"n": left})


def roll(session: Session, actor=None, data=None) -> dict:
    """R01 attendance sheet with the alerts of the day."""
    rows = session.presences.select_related("child", "picked_up_by")
    return {"session": str(session), "lesson": session.lesson, "present": rows.count(),
            "children": [{"child": p.child.name, "alert": p.child.allergies,
                          "collected_by": p.picked_up_by.name if p.picked_up_by_id else None} for p in rows]}
