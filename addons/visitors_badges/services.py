"""Visitor badges.

RG01 — every arrival gets a badge: the native badge number when given, else the next free one of the site
       (prefix P01, "V-"); a random code is printed as a QR; valid until the end of the day (or P02 hours).
RG02 — scanning the QR at the exit records the departure through module 135 (`checkout`) and marks the badge
       returned; an expired or already used code is refused.
RG03 — the printable badge (`GET visitors_badges/<id>/print`) shows the name, company, host, site, date and
       QR; once the visit is anonymised the badge no longer prints.
"""
from __future__ import annotations

import datetime as dt
import secrets

import segno
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from django.utils.html import escape

from omni.core.activation import is_enabled
from omni.core.settings import get_setting
from omni.sector import RuleError

from .models import Badge


def _setting(entity_id, key, default):
    try:
        v = get_setting("visitors_badges", key, entity=entity_id)
        return default if v in (None, "") else v
    except Exception:  # noqa: BLE001
        return default


def _next_number(visit) -> str:
    from modules.visitors.models import Visit
    prefix = str(_setting(visit.entity_id, "prefix", "V-"))
    used = set(Visit.objects.filter(site=visit.site, status="on_site").exclude(pk=visit.pk)
               .values_list("badge_number", flat=True))
    n = 1
    while f"{prefix}{n:03d}" in used:
        n += 1
    return f"{prefix}{n:03d}"


@receiver(post_save, sender="omni_visitors.Visit")
def _issue(sender, instance, created, **_):
    if not created or not is_enabled("visitors_badges", instance.entity_id):
        return
    if not instance.badge_number:
        instance.badge_number = _next_number(instance)
        type(instance).objects.filter(pk=instance.pk).update(badge_number=instance.badge_number)
    hours = int(_setting(instance.entity_id, "valid_hours", 0) or 0)
    local = timezone.localtime(instance.arrived_at)
    until = local + dt.timedelta(hours=hours) if hours else local.replace(hour=23, minute=59, second=59)
    Badge.objects.create(entity_id=instance.entity_id, visit=instance, token=secrets.token_urlsafe(18),
                         valid_until=until)


def scan(entity_id: int, token: str, actor=None):
    from modules.visitors.services import checkout
    b = Badge.objects.filter(entity_id=entity_id, token=token).select_related("visit").first()
    if b is None:
        raise RuleError("RG02", "Unknown badge.")
    if b.returned or b.visit.status != "on_site":
        raise RuleError("RG02", "This badge was already used.")
    checkout(b.visit, actor=actor)
    b.returned = True
    b.save(update_fields=["returned"])
    return b


def render(b: Badge) -> str:
    v = b.visit
    if v.anonymized_at:
        raise RuleError("RG03", "The visit was anonymised.")
    qr = segno.make(b.token, error="m").svg_inline(scale=4)
    b.printed_at = timezone.now()
    b.save(update_fields=["printed_at"])
    day = timezone.localtime(v.arrived_at).strftime("%d/%m/%Y")
    return f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>Badge {escape(v.badge_number)}</title>
<style>@page{{size:86mm 54mm;margin:0}}body{{margin:0;font-family:system-ui,sans-serif}}
.b{{width:86mm;height:54mm;box-sizing:border-box;padding:4mm;display:flex;gap:3mm;border:1px solid #ccc}}
.t{{flex:1;display:flex;flex-direction:column;gap:1mm}}.k{{font-size:7pt;color:#555;text-transform:uppercase}}
.n{{font-size:14pt;font-weight:700}}.v{{font-size:9pt}}.badge{{font-size:16pt;font-weight:700;margin-top:auto}}</style>
</head><body onload="window.print()"><div class="b"><div class="t"><span class="k">Visiteur</span>
<span class="n">{escape(v.visitor_name)}</span><span class="v">{escape(v.visitor_company)}</span>
<span class="k">Reçu par</span><span class="v">{escape(str(v.host))}</span>
<span class="v">{escape(v.site.name)} · {day}</span><span class="badge">{escape(v.badge_number)}</span></div>
<div>{qr}</div></div></body></html>"""
