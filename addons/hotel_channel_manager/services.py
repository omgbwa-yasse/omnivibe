"""Push availability and rates; turn the sites' bookings into reservations of module 46."""
from __future__ import annotations

import datetime as dt
import hmac
import logging
import os
from decimal import ROUND_HALF_UP, Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from addons.connectors import services as conn
from addons.connectors.services import ProviderError
from modules.hotel import services as hotel
from modules.hotel.models import Reservation, RoomType
from omni.core import audit
from omni.core.activation import is_enabled
from omni.core.models import Entity
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting

from .models import CHANNELS, ChannelBooking, ChannelMapping
from .providers import PROVIDERS

NAME = "hotel_channel_manager"
logger = logging.getLogger("omni.hotel_channel_manager")
CONNECTOR = conn.Connector(name=NAME, label="Channel manager (Booking.com, Expedia)", perm="hotel.view",
                           providers=PROVIDERS, href="/hotel/channels")


def conf(key: str, entity_id: int):
    return get_setting(NAME, key, entity=entity_id)


# ── Out: availability and rates ───────────────────────────────────────────────────────────────
def online_rate(m: ChannelMapping) -> Decimal:
    rate = m.room_type.nightly_rate * (1 + m.markup / 100)
    return rate.quantize(Decimal("1"), ROUND_HALF_UP)


def ari(m: ChannelMapping, start: dt.date, days: int) -> list[dict]:
    rate = online_rate(m)
    out = []
    for k in range(days):
        d = start + dt.timedelta(days=k)
        out.append({"external_room": m.external_room, "external_rate": m.external_rate, "date": d.isoformat(),
                    "availability": max(0, hotel.free_rooms_count(m.room_type, d, d + dt.timedelta(days=1))),
                    "rate": str(rate)})
    return out


def push(entity_id: int, *, only_dirty: bool = True) -> int:
    qs = ChannelMapping.objects.filter(entity_id=entity_id, active=True).select_related("room_type")
    if only_dirty:
        qs = qs.filter(dirty=True)
    p = CONNECTOR.provider(entity_id)
    days, n = int(conf("days_ahead", entity_id)), 0
    for m in qs:
        items = ari(m, timezone.localdate(), days)
        try:
            with conn.call(NAME, entity_id, "disponibilités et prix", provider=p.code) as note:
                p.push(entity_id, items)
                note["detail"] = f"{m.room_type.name} : {len(items)} nuit(s), {items[0]['availability']} libre(s) ce soir"  # noqa: E501
        except Exception as e:
            m.push_error = str(e)[:300] if isinstance(e, ProviderError) else "Le channel manager n'a pas répondu."
            m.save(update_fields=["push_error"])
            continue
        m.dirty, m.pushed_at, m.push_error = False, timezone.now(), ""
        m.save(update_fields=["dirty", "pushed_at", "push_error"])
        n += 1
    return n


def on_hotel_change(event: str, payload: dict) -> None:
    res = Reservation.objects.filter(pk=payload.get("id")).first()
    if res and is_enabled(NAME, res.entity_id):
        ChannelMapping.objects.filter(room_type_id=res.room_type_id).update(dirty=True)


# ── In: bookings ──────────────────────────────────────────────────────────────────────────────
def _guest(entity_id: int, g: dict):
    from modules.contacts.models import Contact
    name = (g.get("name") or "").strip() or "Client des sites de réservation"
    email = (g.get("email") or "").strip()
    found = Contact.objects.filter(entity_id=entity_id, email=email).first() if email else None
    return found or Contact.objects.create(entity_id=entity_id, kind="person", name=name[:200], email=email,
                                           phone=(g.get("phone") or "")[:40])


def receive(entity_id: int, b: dict) -> ChannelBooking:
    """Record one booking revision (idempotent on channel + external id), then apply it."""
    channel = b.get("channel") if b.get("channel") in dict(CHANNELS) else "other"
    ext = str(b.get("external_id") or "").strip()[:80]
    if not ext:
        raise ValidationError({"external_id": "Numéro de réservation du site manquant."})
    cb, created = ChannelBooking.objects.get_or_create(entity_id=entity_id, channel=channel, external_id=ext,
                                                       defaults={"payload": b})
    if not created:
        cb.payload = b
    cb.guest_name = ((b.get("guest") or {}).get("name") or "")[:200]
    cb.arrival = dt.date.fromisoformat(b["arrival"]) if b.get("arrival") else cb.arrival
    cb.departure = dt.date.fromisoformat(b["departure"]) if b.get("departure") else cb.departure
    cb.total = Decimal(str(b["total"])) if b.get("total") not in (None, "") else cb.total
    cb.save()
    return apply(cb)


def apply(cb: ChannelBooking) -> ChannelBooking:
    b, e = cb.payload, cb.entity_id
    try:
        with transaction.atomic():
            if b.get("status") == "cancelled":
                if cb.reservation and cb.reservation.state == Reservation.State.CONFIRMED:
                    hotel.cancel(cb.reservation)
                cb.status, cb.error = "cancelled", ""
            else:
                m = ChannelMapping.objects.filter(entity_id=e, external_room=str(b.get("room"))).select_related(
                    "room_type").first()
                if m is None:
                    raise ValidationError(f"Type de chambre inconnu chez Omni : {b.get('room')}.")
                old = cb.reservation
                if old and old.state == Reservation.State.CONFIRMED:
                    hotel.cancel(old)          # a modification: the old dates free their room first
                res = hotel.reserve(guest=_guest(e, b.get("guest") or {}), room_type=m.room_type,
                                    arrival=cb.arrival, departure=cb.departure, adults=int(b.get("adults") or 1),
                                    children=int(b.get("children") or 0), channel="ota")
                nights = (cb.departure - cb.arrival).days
                if cb.total and nights:
                    res.rate = (cb.total / nights).quantize(Decimal("1"), ROUND_HALF_UP)
                    res.save(update_fields=["rate"])
                cb.reservation, cb.status, cb.error = res, "modified" if old else "created", ""
            cb.save()
    except ValidationError as err:
        cb.status = "refused" if "disponible" in " ".join(err.messages) else "error"
        cb.error = " ".join(err.messages)[:300]
        cb.save(update_fields=["status", "error", "updated_at"])
        audit.log(actor=None, action="hotel.channel_booking_refused", obj=cb, entity_id=e, data={"error": cb.error})
    ChannelMapping.objects.filter(entity_id=e).update(dirty=True)
    return cb


def pull(entity_id: int) -> int:
    p = CONNECTOR.provider(entity_id)
    with conn.call(NAME, entity_id, "réservations", provider=p.code, direction="in") as note:
        revisions = p.fetch(entity_id)
        note["detail"] = f"{len(revisions)} révision(s)"
    for b in revisions:
        try:
            receive(entity_id, b)
            if b.get("revision"):
                p.ack(entity_id, b["revision"])
        except Exception:
            logger.exception("channel booking %s", b.get("external_id"))
    return len(revisions)


def sync(entity_id: int) -> dict:
    got = pull(entity_id)
    return {"bookings": got, "pushed": push(entity_id)}


def sync_all() -> int:
    n = 0
    for ent in Entity.objects.all():
        if is_enabled(NAME, ent.pk) and ChannelMapping.objects.filter(entity_id=ent.pk, active=True).exists():
            try:
                sync(ent.pk)
                n += 1
            except Exception:
                logger.exception("channel sync entity %s", ent.pk)
    return n


def webhook(entity_id: int, secret: str) -> int:
    """The channel manager says « something changed »: we fetch ourselves; the body is never trusted."""
    expected = os.environ.get("OMNI_CHANNEX_WEBHOOK_SECRET", "")
    if not expected or not hmac.compare_digest(expected, secret or ""):
        raise ValidationError({"secret": "Signature du webhook invalide."})
    return pull(entity_id)


# ── Screen ────────────────────────────────────────────────────────────────────────────────────
def overview(actor, entity_id: int) -> dict:
    ensure_perm(actor, "hotel.view", entity_id=entity_id)
    maps = {m.room_type_id: m for m in ChannelMapping.objects.filter(entity_id=entity_id)}
    types = []
    for rt in RoomType.objects.filter(entity_id=entity_id).order_by("name"):
        m = maps.get(rt.pk)
        types.append({"id": rt.pk, "name": rt.name, "rate": str(rt.nightly_rate), "rooms": rt.rooms.count(),
                      "tonight": hotel.free_rooms_count(rt, timezone.localdate(),
                                                        timezone.localdate() + dt.timedelta(days=1)),
                      "mapping": None if m is None else {
                          "external_room": m.external_room, "external_rate": m.external_rate, "markup": str(m.markup),
                          "online_rate": str(online_rate(m)), "active": m.active, "dirty": m.dirty,
                          "pushed_at": m.pushed_at.isoformat() if m.pushed_at else None, "error": m.push_error}})
    bookings = [{"id": b.pk, "channel": b.get_channel_display(), "external_id": b.external_id,
                 "guest": b.guest_name, "arrival": b.arrival.isoformat() if b.arrival else None,
                 "departure": b.departure.isoformat() if b.departure else None,
                 "total": str(b.total) if b.total is not None else None, "status": b.status,
                 "status_label": b.get_status_display(), "error": b.error,
                 "reservation": b.reservation.number if b.reservation else None,
                 "received_at": b.received_at.isoformat()}
                for b in ChannelBooking.objects.filter(entity_id=entity_id).select_related("reservation")[:50]]
    return {"provider": conf("provider", entity_id), "types": types, "bookings": bookings}


def save_mapping(actor, entity_id: int, data: dict) -> ChannelMapping:
    ensure_perm(actor, "hotel.manage", entity_id=entity_id)
    rt = RoomType.objects.filter(pk=data.get("room_type"), entity_id=entity_id).first()
    if rt is None:
        raise ValidationError({"room_type": "Type de chambre inconnu."})
    code = str(data.get("external_room") or "").strip()
    if not code:
        raise ValidationError({"external_room": "Code du type de chambre chez le channel manager obligatoire."})
    try:
        markup = Decimal(str(data.get("markup") or "0"))
    except Exception:
        raise ValidationError({"markup": "Majoration invalide."}) from None
    if not Decimal("-50") <= markup <= Decimal("100"):
        raise ValidationError({"markup": "Majoration entre -50 % et 100 %."})
    m, _ = ChannelMapping.objects.update_or_create(room_type=rt, defaults={
        "entity_id": entity_id, "external_room": code[:80], "external_rate": str(data.get("external_rate") or "")[:80],
        "markup": markup, "active": str(data.get("active", "1")) not in ("0", "false", "False"), "dirty": True})
    return m


def run_sync(actor, entity_id: int) -> dict:
    ensure_perm(actor, "hotel.operate", entity_id=entity_id)
    out = sync(entity_id)
    ChannelMapping.objects.filter(entity_id=entity_id, active=True).update(dirty=True)
    out["pushed"] += push(entity_id)
    return out


def simulate(actor, entity_id: int, data: dict) -> ChannelBooking:
    """Demo only: a booking « arrives » from Booking.com or Expedia."""
    ensure_perm(actor, "hotel.operate", entity_id=entity_id)
    if conf("provider", entity_id) != "demo":
        raise ValidationError({"provider": "La simulation n'existe qu'avec le fournisseur de démonstration."})
    m = ChannelMapping.objects.filter(entity_id=entity_id, active=True).select_related("room_type").first()
    if m is None:
        raise ValidationError({"mapping": "Reliez d'abord un type de chambre."})
    if data.get("cancel"):
        cb = ChannelBooking.objects.filter(entity_id=entity_id, pk=data["cancel"]).first()
        if cb is None:
            raise ValidationError({"cancel": "Réservation inconnue."})
        return receive(entity_id, {**cb.payload, "status": "cancelled"})
    arrival = timezone.localdate() + dt.timedelta(days=int(data.get("in_days") or 3))
    nights = int(data.get("nights") or 2)
    channel = "expedia" if data.get("channel") == "expedia" else "booking"
    n = ChannelBooking.objects.filter(entity_id=entity_id).count() + 1
    return receive(entity_id, {
        "channel": channel, "external_id": f"{'BK' if channel == 'booking' else 'EX'}-DEMO-{n:04d}", "status": "new",
        "room": m.external_room, "arrival": arrival.isoformat(),
        "departure": (arrival + dt.timedelta(days=nights)).isoformat(), "adults": 2, "children": 0,
        "total": str(online_rate(m) * nights),
        "guest": {"name": data.get("guest") or "Claire Démo", "email": "", "phone": ""}})


def register() -> None:
    conn.register(CONNECTOR)
