"""135 Visitors — services (docs/02-activites.md, 03-etats.md).

H1 — the visitor is a Contact person (company: a Contact organisation) of the same entity; the visit keeps a
     snapshot of the name and company; the Contact is never modified.
H3 — one visit on site per visitor; one badge per site among visits on site; no visit on an inactive site.
A09 — check-out only from on_site; A11 deny / A12 cancel need a reason; a closed visit never reopens.
RG-ANON — past P01 months (12, 0 = never), the personal fields are erased (`anonymise`), status unchanged.
"""
from __future__ import annotations

import datetime as dt

from django.db.models.signals import post_save, pre_delete, pre_save
from django.dispatch import receiver
from django.utils import timezone

from omni.core.settings import get_setting
from omni.sector import RuleError, emit, transition

from .models import Visit, VisitorSite

S = Visit.Status
PERSONAL = ("visitor_name", "visitor_company", "vehicle_plate", "id_number", "notes")


def _setting(entity_id, key, default):
    try:
        v = get_setting("visitors", key, entity=entity_id)
        return default if v is None else v
    except Exception:  # noqa: BLE001
        return default


@receiver(pre_save, sender=VisitorSite)
def _site(sender, instance: VisitorSite, **_):
    if instance.pk and not instance.is_active and Visit.objects.filter(site_id=instance.pk, status=S.ON_SITE).exists():
        raise RuleError("H3", "Visitors are still on this site.", "is_active")


@receiver(pre_save, sender=Visit)
def _arrival(sender, instance: Visit, **_):
    if instance.pk:
        old = Visit.objects.get(pk=instance.pk)
        if old.status != S.ON_SITE and old.anonymized_at is None and any(
                getattr(old, f) != getattr(instance, f) for f in ("purpose", "host_id", "badge_number", "companions")):
            raise RuleError("A12", "A closed visit is no longer changed.")
        return
    v = instance
    if not v.site.is_active:
        raise RuleError("H3", "This site is inactive.", "site")
    if v.site.entity_id != v.entity_id or v.visitor.entity_id != v.entity_id:
        raise RuleError("H1", "Choose a site and a visitor of the entity.")
    if getattr(v.visitor, "kind", "person") != "person":
        raise RuleError("H1", "The visitor is a person.", "visitor")
    if v.company_id and getattr(v.company, "kind", "company") == "person":
        raise RuleError("H1", "The company is an organisation.", "company")
    if not v.purpose.strip():
        raise RuleError("A05", "Give the purpose of the visit.", "purpose")
    if Visit.objects.filter(visitor=v.visitor, status=S.ON_SITE).exists():
        raise RuleError("H3", "This visitor is already on site.", "visitor")
    if v.badge_number and Visit.objects.filter(site=v.site, badge_number=v.badge_number, status=S.ON_SITE).exists():
        raise RuleError("H3", "This badge is already in use on the site.", "badge_number")
    v.visitor_name = v.visitor.name[:160]
    v.visitor_company = (v.company.name if v.company_id else "")[:160]


@receiver(pre_delete, sender=Visit)
@receiver(pre_delete, sender=VisitorSite)
def _no_delete(sender, instance, **_):
    raise RuleError("H5", "Nothing is deleted: close, deny or cancel the visit; deactivate the site.")


@receiver(post_save, sender=Visit)
def _arrived(sender, instance: Visit, created, **_):
    if created:
        announce(instance)


def announce(v: Visit) -> None:
    if _setting(v.entity_id, "notify_host", True):
        emit("visitor.arrived", v, recipient_ids=[v.host_id], title=f"Votre visiteur {v.visitor_name} est arrivé",
             site=v.site.name, link=f"/apps/visitors/visit/{v.pk}")


def checkout(v: Visit, *, actor=None, **_):
    transition(v, S.CHECKED_OUT, allowed=(S.ON_SITE,), action="checkout", field="status")
    v.departed_at = max(timezone.now(), v.arrived_at)
    v.save()
    emit("visitor.checked_out", v, badge=v.badge_number)
    return v


def deny(v: Visit, *, actor=None, reason: str = "", **_):
    if not reason.strip():
        raise RuleError("A11", "Give the reason for the denial.", "reason")
    transition(v, S.DENIED, allowed=(S.ON_SITE,), action="deny", field="status")
    v.deny_reason = reason[:500]
    v.save()
    emit("visitor.denied", v, recipient_ids=[v.host_id], title="Accès refusé à votre visiteur")
    return v


def cancel(v: Visit, *, actor=None, reason: str = "", **_):
    if not reason.strip():
        raise RuleError("A12", "Give the reason for the cancellation.", "reason")
    transition(v, S.CANCELLED, allowed=(S.ON_SITE,), action="cancel", field="status")
    v.cancel_reason = reason[:500]
    v.save()
    emit("visitor.visit_cancelled", v)
    return v


def deactivate(site: VisitorSite, *, actor=None, **_):
    site.is_active = False
    site.save()
    return site


def reactivate(site: VisitorSite, *, actor=None, **_):
    site.is_active = True
    site.save()
    return site


def on_site(entity_id: int, site=None):
    """A14 — evacuation list: only the visits on site."""
    qs = Visit.objects.filter(entity_id=entity_id, status=S.ON_SITE).select_related("site", "host")
    return qs.filter(site=site) if site else qs


def anonymise(now=None) -> int:
    now = now or timezone.now()
    n = 0
    for entity_id in Visit.objects.filter(anonymized_at__isnull=True).exclude(status=S.ON_SITE).values_list(
            "entity_id", flat=True).distinct():
        months = int(_setting(entity_id, "retention.months", 12) or 0)
        if months <= 0:
            continue
        limit = now - dt.timedelta(days=30 * months)
        for v in Visit.objects.filter(entity_id=entity_id, anonymized_at__isnull=True, arrived_at__lt=limit).exclude(
                status=S.ON_SITE):
            Visit.objects.filter(pk=v.pk).update(anonymized_at=now, id_type="", **{f: "" for f in PERSONAL})
            emit("visitor.anonymized", v)
            n += 1
    return n
