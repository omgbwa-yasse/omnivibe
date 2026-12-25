"""Link, two-way sync and ICS feed of the personal calendar."""
from __future__ import annotations

import datetime as dt
import logging
import os

from django.core import signing
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from addons.connectors import services as conn
from addons.connectors.services import ProviderError
from modules.calendar.models import Event
from modules.calendar.services import calendar as cal
from omni.core import secrets
from omni.core.activation import is_enabled
from omni.core.settings import get_setting

from .models import CalendarLink, DemoExternalEvent, EventLink, Feed
from .providers import PROVIDERS

NAME = "calendar_sync"
logger = logging.getLogger("omni.calendar_sync")
CONNECTOR = conn.Connector(name=NAME, label="Agendas Google et Outlook", perm="calendar.view_event",
                           providers=PROVIDERS, href="/calendar/sync")
STATE_SALT = "omni.calendar_sync.oauth"


def conf(key: str, entity_id: int):
    return get_setting(NAME, key, entity=entity_id)


def api_url() -> str:
    return os.environ.get("OMNI_PUBLIC_API_URL", "http://127.0.0.1:8000/api/v1").rstrip("/")


def web_url() -> str:
    return os.environ.get("OMNI_PUBLIC_WEB_URL", "http://localhost:3000").rstrip("/")


def _check(user, entity_id: int) -> None:
    if not is_enabled(NAME, entity_id):
        raise ValidationError({"entity": "Synchronisation des agendas non installée pour cette entité."})
    if not cal.permissions_in(user, entity_id, ["calendar.view_event"]) and not user.is_superuser:
        from omni.core.permissions import PermissionDenied
        raise PermissionDenied("Accès refusé.")


# ── Link ──────────────────────────────────────────────────────────────────────────────────────
def connect(user, entity_id: int) -> dict:
    """Start linking: the demo is active at once; Google / Microsoft return the consent page address."""
    _check(user, entity_id)
    code = conf("provider", entity_id)
    p = PROVIDERS[code]
    if p.missing():
        raise ValidationError({"provider": "Clés manquantes sur le serveur : " + ", ".join(p.missing()) + "."})
    link, _ = CalendarLink.objects.update_or_create(user=user, entity_id=entity_id, defaults={
        "provider": code, "active": not p.oauth, "cursor": "", "error": "", "credentials": ""})
    link.events.all().delete()
    if not p.oauth:
        link.account = "agenda-simule@exemple.org"
        link.save(update_fields=["account"])
        return {"active": True}
    state = signing.dumps({"link": link.pk}, salt=STATE_SALT)
    return {"active": False, "url": p.authorize_url(f"{api_url()}/calendar_sync/oauth/{code}/callback", state)}


def oauth_callback(provider: str, code: str, state: str) -> CalendarLink:
    try:
        data = signing.loads(state, salt=STATE_SALT, max_age=900)
    except signing.BadSignature:
        raise ValidationError({"state": "Lien d'autorisation invalide ou expiré."}) from None
    link = CalendarLink.objects.filter(pk=data.get("link"), provider=provider).first()
    if link is None:
        raise ValidationError({"state": "Liaison introuvable."})
    p = PROVIDERS[provider]
    with conn.call(NAME, link.entity_id, "autorisation", provider=provider, direction="in"):
        tokens = p.exchange(code, f"{api_url()}/calendar_sync/oauth/{provider}/callback")
    link.credentials, link.active, link.error = secrets.encrypt_json(tokens), True, ""
    link.save(update_fields=["credentials", "active", "error"])
    return link


def disconnect(user, entity_id: int) -> None:
    CalendarLink.objects.filter(user=user, entity_id=entity_id).delete()


# ── Sync ──────────────────────────────────────────────────────────────────────────────────────
def _pull(link: CalendarLink, p) -> int:
    changes, cursor = p.changes(link)
    n = 0
    for c in changes:
        el = EventLink.objects.filter(link=link, external_id=c["external_id"]).select_related("event").first()
        try:
            with transaction.atomic():
                if el:
                    ev = el.event
                    if c["cancelled"]:
                        if ev.status != "cancelled":
                            ev = cal.cancel_event(actor=link.user, event=ev, reason="Annulé dans l'agenda externe.")
                            ev.refresh_from_db()
                            el.omni_updated_at = ev.updated_at
                            el.save(update_fields=["omni_updated_at"])
                            n += 1
                        continue
                    if c["etag"] == el.external_etag or ev.status == "cancelled":
                        continue
                    changes_ = {k: c[k] for k in ("title", "start", "end", "location", "description")
                                if c.get(k) is not None and getattr(ev, k) != c[k]}
                    if changes_:
                        ev = cal.update_event(actor=link.user, event=ev, changes=changes_)
                        n += 1
                    ev.refresh_from_db()
                    el.external_etag, el.omni_updated_at = c["etag"], ev.updated_at
                    el.save(update_fields=["external_etag", "omni_updated_at"])
                elif not c["cancelled"] and c.get("start") and c.get("end"):
                    ev = cal.create_event(actor=link.user, entity_id=link.entity_id, title=c["title"][:200] or "(sans titre)",  # noqa: E501
                                          start=c["start"], end=c["end"], all_day=c["all_day"],
                                          location=(c["location"] or "")[:200], description=c["description"] or "")
                    ev.refresh_from_db()
                    EventLink.objects.create(link=link, event=ev, external_id=c["external_id"],
                                             external_etag=c["etag"], omni_updated_at=ev.updated_at)
                    n += 1
        except ValidationError as e:     # e.g. a conflict refused by Omni's rules: noted, the rest goes on
            logger.info("calendar pull skipped %s: %s", c["external_id"], e)
    if cursor:
        link.cursor = cursor
    return n


def _push(link: CalendarLink, p) -> int:
    personal = cal.ensure_personal_calendar(user=link.user, entity_id=link.entity_id)
    now = timezone.now()
    qs = Event.objects.filter(calendar=personal, end__gte=now - dt.timedelta(days=30),
                              start__lte=now + dt.timedelta(days=int(conf("window_days", link.entity_id))))
    links = {el.event_id: el for el in EventLink.objects.filter(link=link)}
    n = 0
    for ev in qs:
        el = links.get(ev.pk)
        if el and el.omni_updated_at >= ev.updated_at:
            continue                     # unchanged since we last wrote it (or brought it in)
        if ev.status == "cancelled":
            if el:
                p.delete(link, el.external_id)
                el.omni_updated_at = ev.updated_at
                el.save(update_fields=["omni_updated_at"])
                n += 1
            continue
        ext, etag = p.upsert(link, el.external_id if el else None, ev)
        if el:
            el.external_id, el.external_etag, el.omni_updated_at = ext, etag, ev.updated_at
            el.save()
        else:
            EventLink.objects.create(link=link, event=ev, external_id=ext, external_etag=etag,
                                     omni_updated_at=ev.updated_at)
        n += 1
    return n


def sync(link: CalendarLink) -> dict:
    if not link.active:
        raise ValidationError({"link": "Compte externe pas encore autorisé."})
    p = PROVIDERS[link.provider]
    try:
        with conn.call(NAME, link.entity_id, "synchroniser", provider=p.code) as note:
            got = _pull(link, p)
            sent = _push(link, p)
            note["detail"] = f"{got} reçu(s), {sent} envoyé(s)"
    except ProviderError as e:
        link.error = str(e)[:300]
        link.save(update_fields=["error"])
        raise ValidationError({"link": str(e)}) from None
    link.last_sync, link.error = timezone.now(), ""
    link.save(update_fields=["last_sync", "error", "cursor"])
    return {"received": got, "sent": sent}


def sync_mine(user, entity_id: int) -> dict:
    _check(user, entity_id)
    link = CalendarLink.objects.filter(user=user, entity_id=entity_id).first()
    if link is None:
        raise ValidationError({"link": "Reliez d'abord un agenda externe."})
    return sync(link)


def sync_all() -> int:
    n = 0
    for link in CalendarLink.objects.filter(active=True).select_related("user"):
        try:
            sync(link)
            n += 1
        except Exception:
            logger.exception("calendar sync link %s", link.pk)
    return n


# ── ICS feed ──────────────────────────────────────────────────────────────────────────────────
def feed_of(user, entity_id: int) -> Feed:
    _check(user, entity_id)
    return Feed.objects.get_or_create(user=user, entity_id=entity_id)[0]


def new_feed(user, entity_id: int) -> Feed:
    Feed.objects.filter(user=user, entity_id=entity_id).delete()
    return feed_of(user, entity_id)


def feed_ics(token) -> bytes:
    from modules.calendar import selectors
    from modules.calendar.ics import render
    from modules.calendar.settings import timezone_name
    f = Feed.objects.filter(token=token).select_related("user").first()
    if f is None or not f.user.is_active or not is_enabled(NAME, f.entity_id):
        raise ValidationError({"token": "Adresse inconnue."})
    now = timezone.now()
    qs = selectors.in_range(selectors.visible_events(f.user, f.entity_id), now - dt.timedelta(days=30),
                            now + dt.timedelta(days=int(conf("window_days", f.entity_id))))
    return render(qs, can_see=lambda e: selectors.can_see_detail(f.user, e), tz_name=timezone_name(f.entity_id),
                  name="Omni")


# ── Screen ────────────────────────────────────────────────────────────────────────────────────
def overview(user, entity_id: int) -> dict:
    _check(user, entity_id)
    link = CalendarLink.objects.filter(user=user, entity_id=entity_id).first()
    f = feed_of(user, entity_id)
    out = {"provider": conf("provider", entity_id), "provider_label": PROVIDERS[conf("provider", entity_id)].label,
           "feed_url": f"{api_url()}/calendar_sync/feed/{f.token}.ics", "link": None, "demo_events": []}
    if link:
        out["link"] = {"provider": link.provider, "provider_label": link.get_provider_display(), "active": link.active,
                       "account": link.account, "last_sync": link.last_sync.isoformat() if link.last_sync else None,
                       "error": link.error, "paired": link.events.count()}
        if link.provider == "demo":
            out["demo_events"] = [{"id": d.pk, "title": d.title, "start": d.start.isoformat(), "end": d.end.isoformat(),
                                   "cancelled": d.cancelled}
                                  for d in DemoExternalEvent.objects.filter(link=link).order_by("start")[:50]]
    return out


def demo_add(user, entity_id: int, data: dict) -> DemoExternalEvent:
    """Demo: an event typed « in Google Agenda » (the simulated outside calendar)."""
    from django.db.models import Max
    link = CalendarLink.objects.filter(user=user, entity_id=entity_id, provider="demo").first()
    if link is None:
        raise ValidationError({"link": "Reliez d'abord l'agenda simulé."})
    if data.get("cancel"):
        row = DemoExternalEvent.objects.filter(link=link, pk=data["cancel"]).first()
        if row is None:
            raise ValidationError({"cancel": "Événement inconnu."})
        row.cancelled, row.seq = True, (DemoExternalEvent.objects.filter(link=link).aggregate(m=Max("seq"))["m"] or 0) + 1  # noqa: E501
        row.save()
        return row
    title = str(data.get("title") or "").strip()
    if not title:
        raise ValidationError({"title": "Titre obligatoire."})
    days = int(data.get("in_days") or 1)
    start = (timezone.localtime() + dt.timedelta(days=days)).replace(hour=int(data.get("hour") or 10), minute=0,
                                                                     second=0, microsecond=0)
    seq = (DemoExternalEvent.objects.filter(link=link).aggregate(m=Max("seq"))["m"] or 0) + 1
    import uuid
    return DemoExternalEvent.objects.create(link=link, external_id=f"ext-{uuid.uuid4().hex[:10]}", title=title[:200],
                                            start=start, end=start + dt.timedelta(hours=1),
                                            location=str(data.get("location") or "")[:200], seq=seq)


def register() -> None:
    conn.register(CONNECTOR)
