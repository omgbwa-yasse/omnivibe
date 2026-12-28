"""Contact preferences per channel.

RG01 — one preference per contact, channel and purpose; every change is kept (Change), never deleted.
RG02 — `may_contact(contact, channel, purpose)`: marketing needs an explicit yes (opt-in, P01 true);
       service messages are allowed unless refused. Other modules (marketing, communication, SMS…) ask before
       sending; `GET contacts_consent/check?contact=&channel=&purpose=` answers.
RG03 — `opt_out(contact, channel)` records a refusal for every purpose of that channel except service messages
       (e.g. a "STOP" answer); `opt_out_everything` refuses all marketing.
RG04 — an archived or merged contact is never contacted for marketing.
"""
from __future__ import annotations

from django.db.models.signals import post_save
from django.dispatch import receiver
from django.http import JsonResponse

from omni.core.settings import get_setting
from omni.sector import emit

from .models import CHANNELS, Change, Preference

P = Preference.Purpose


def _optin(entity_id) -> bool:
    try:
        v = get_setting("contacts_consent", "marketing_opt_in", entity=entity_id)
        return True if v is None else bool(v)
    except Exception:  # noqa: BLE001
        return True


@receiver(post_save, sender=Preference)
def _history(sender, instance: Preference, **_):
    last = instance.changes.first()
    if last is None or last.allowed != instance.allowed:
        Change.objects.create(entity_id=instance.entity_id, preference=instance, allowed=instance.allowed,
                              source=instance.source, by=instance.created_by)
        emit("contacts_consent.changed", instance, contact=str(instance.contact_id), channel=instance.channel,
             purpose=instance.purpose, allowed=instance.allowed)


def set_preference(contact, channel: str, allowed: bool, *, purpose: str = P.MARKETING, source: str = "",
                   proof: str = "", actor=None) -> Preference:
    p, _c = Preference.objects.get_or_create(contact=contact, channel=channel, purpose=purpose, defaults={
        "entity_id": contact.entity_id, "allowed": allowed, "source": source or "saisie", "proof": proof,
        "created_by": actor})
    if not _c and p.allowed != allowed:
        p.allowed, p.source, p.proof = allowed, source or "saisie", proof
        p.save()
    return p


def may_contact(contact, channel: str, purpose: str = P.MARKETING) -> bool:
    p = Preference.objects.filter(contact=contact, channel=channel, purpose=purpose).first()
    if purpose == P.SERVICE:
        return p.allowed if p else True
    if contact.archived_at or contact.merged_into_id:
        return False
    if p is not None:
        return p.allowed
    return not _optin(contact.entity_id)


def opt_out(contact, channel: str, *, source: str = "STOP", actor=None) -> Preference:
    return set_preference(contact, channel, False, source=source, actor=actor)


def opt_out_everything(contact, *, source: str = "demande", actor=None) -> int:
    for ch, _l in CHANNELS:
        opt_out(contact, ch, source=source, actor=actor)
    return len(CHANNELS)


def check_view(request):
    from modules.contacts.models.contact import Contact
    from omni.core.permissions import has_perm
    from omni.api import _auth
    if denied := _auth(request):
        return denied
    c = Contact.objects.filter(pk=request.GET.get("contact")).first()
    if c is None or not has_perm(request.user, "contacts_consent.view", entity_id=c.entity_id):
        return JsonResponse({"detail": "not found"}, status=404)
    return JsonResponse({"allowed": may_contact(c, request.GET.get("channel", "email"),
                                                request.GET.get("purpose", P.MARKETING))})
