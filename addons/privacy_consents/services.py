"""Consents (GDPR art. 7, Cameroon law 2024-017 on personal data, as configured).

RG01 — a consent is recorded only for a processing based on consent (legal basis "consent"), with the wording shown
       and how it was collected; one active consent per person and processing (a new one replaces the old one).
RG02 — consent is withdrawn as easily as it was given: `withdraw` (from the record, or from a native
       withdrawal request of module privacy once answered); the history keeps every step, never deleted.
RG03 — a consent past its validity date expires (daily task privacy_consents_expire).
RG04 — `has_consent(contact, processing)` is the question other modules ask before using the data;
       `GET privacy_consents/check?contact=&processing=` answers it.
"""
from __future__ import annotations

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.http import JsonResponse
from django.utils import timezone

from omni.sector import RuleError, emit, transition

from .models import Consent, History

C = Consent.State


@receiver(pre_save, sender=Consent)
def _check(sender, instance: Consent, **_):
    if instance.pk:
        return
    if instance.processing.legal_basis != "consent":
        raise RuleError("RG01", "This processing is not based on consent.", "processing")
    if instance.processing.entity_id != instance.entity_id or instance.contact.entity_id != instance.entity_id:
        raise RuleError("RG01", "Choose a person and a processing of the entity.")


@receiver(post_save, sender=Consent)
def _recorded(sender, instance: Consent, created, **_):
    if not created:
        return
    for old in Consent.objects.filter(contact=instance.contact, processing=instance.processing,
                                      state=C.GIVEN).exclude(pk=instance.pk):
        old.state = C.EXPIRED
        old.save(update_fields=["state"])
        History.objects.create(entity_id=old.entity_id, consent=old, event="replaced", note=f"→ {instance.pk}")
    History.objects.create(entity_id=instance.entity_id, consent=instance, event="given", note=instance.channel)
    emit("privacy_consents.given", instance, contact=str(instance.contact_id), processing=str(instance.processing_id))


def withdraw(c: Consent, *, actor=None, note: str = "", **_):
    transition(c, C.WITHDRAWN, allowed=(C.GIVEN,), action="withdraw")
    c.withdrawn_at = timezone.now()
    c.save()
    History.objects.create(entity_id=c.entity_id, consent=c, event="withdrawn", by=actor, note=note[:300])
    emit("privacy_consents.withdrawn", c, contact=str(c.contact_id), processing=str(c.processing_id))
    return c


def has_consent(contact, processing) -> bool:
    today = timezone.localdate()
    return Consent.objects.filter(contact=contact, processing=processing, state=C.GIVEN).exclude(
        expires_on__lt=today).exists()


def expire(today=None) -> int:
    today = today or timezone.localdate()
    n = 0
    for c in Consent.objects.filter(state=C.GIVEN, expires_on__lt=today):
        c.state = C.EXPIRED
        c.save(update_fields=["state"])
        History.objects.create(entity_id=c.entity_id, consent=c, event="expired")
        n += 1
    return n


def on_request_answered(event: str, payload: dict) -> None:
    """A native withdrawal request answered: the person's consents on its processings are withdrawn."""
    from modules.contacts.models.contact import Contact
    from modules.privacy.models import SubjectRequest
    r = SubjectRequest.objects.filter(pk=payload.get("id")).first()
    if r is None or r.kind != "withdrawal" or not r.requester_contact:
        return
    who = Contact.objects.filter(entity_id=r.entity_id).filter(email__iexact=r.requester_contact) | \
        Contact.objects.filter(entity_id=r.entity_id, phone=r.requester_contact)
    procs = list(r.processings.values_list("pk", flat=True))
    qs = Consent.objects.filter(contact__in=who, state=C.GIVEN)
    if procs:
        qs = qs.filter(processing_id__in=procs)
    for c in qs:
        withdraw(c, note=f"Demande {r.number}")


def check_view(request):
    from modules.contacts.models.contact import Contact
    from modules.privacy.models import Processing
    from omni.core.permissions import has_perm
    from omni.api import _auth
    if denied := _auth(request):
        return denied
    contact = Contact.objects.filter(pk=request.GET.get("contact")).first()
    proc = Processing.objects.filter(pk=request.GET.get("processing")).first()
    if contact is None or proc is None or not has_perm(request.user, "privacy_consents.view",
                                                      entity_id=contact.entity_id):
        return JsonResponse({"detail": "not found"}, status=404)
    return JsonResponse({"consent": has_consent(contact, proc)})
