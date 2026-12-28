"""Rules of the evangelism add-on (RG01–RG04)."""

from __future__ import annotations

from django.db.models import Count, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.vertical import require

from .models import Campaign, FieldContact, Outing


def validate_campaign(c: Campaign) -> None:
    require(c.end >= c.start, "RG01", _("The end is before the start."), "end")


def validate_outing(o: Outing) -> None:
    require(o.zone.campaign_id == o.team.campaign_id, "RG01", _("The zone is in another campaign."), "zone")
    c = o.team.campaign
    require(c.start <= o.date <= c.end, "RG01", _("The outing is outside the campaign."), "date")


def validate_contact(fc: FieldContact) -> None:
    """RG02 a phone number is kept only with the person's consent (personal data)."""
    if fc.phone.strip():
        require(fc.consent, "RG02", _("Keep the phone number only if the person agrees to be contacted."), "consent")


def to_visitor(fc: FieldContact, actor, data) -> dict:
    """RG03 the person came to church: a visitor record is opened (and the default integration path started)."""
    require(fc.status in ("new", "followed"), "RG03", _("Already handled."))
    from modules.church import services as church
    from modules.church.models import Member
    from modules.contacts.services.contact import create_contact

    person = create_contact(actor=actor, entity_id=fc.entity_id, kind="person", name=fc.name, allow_duplicate=True,
                            **({"phone": fc.phone} if fc.phone and fc.consent else {}))
    m = Member.objects.create(entity_id=fc.entity_id, contact=person, first_visit=timezone.localdate(),
                              created_by=actor)
    started = None
    try:
        started = church.start_path(m, actor, {})
    except Exception:  # noqa: BLE001 — no default path configured: the visitor is still recorded
        started = None
    FieldContact.objects.filter(pk=fc.pk).update(status="visitor", member_ref=str(m.pk))
    return {"member_id": m.pk, "integration": bool(started)}


def campaign_report(c: Campaign, actor=None, data=None) -> dict:
    """R01 outings, hours, people met by interest, visitors gained, against the goal."""
    outs = Outing.objects.filter(team__campaign=c, status="done")
    contacts = FieldContact.objects.filter(outing__team__campaign=c)
    return {
        "campaign": c.name,
        "outings": outs.count(),
        "hours": str(outs.aggregate(s=Sum("hours"))["s"] or 0),
        "tracts": outs.aggregate(s=Sum("tracts"))["s"] or 0,
        "met": contacts.count(),
        "goal": c.goal_contacts,
        "by_interest": dict(contacts.values_list("interest").annotate(n=Count("id"))),
        "visitors": contacts.filter(status="visitor").count(),
    }
