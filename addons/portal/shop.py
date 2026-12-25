"""Public booking and sale pages: an offer (tickets, appointments, trips…) declared by an add-on, an order
paid online, then the records issued (tickets, confirmed appointment…).

An add-on registers an `Offer` in OFFERS. The order holds what it needs (seat, slot) until it expires; the
payment goes through Payments + mobile money (portal.billing); `fulfil` issues the records once paid.
"""
from __future__ import annotations

import datetime as dt
import logging
import re
import uuid
from dataclasses import dataclass
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from omni.core import audit
from omni.core.activation import is_enabled

from .models import OnlineOrder

HOLD_MINUTES = 30
MAX_QUANTITY = 10
KIND = "omni_portal.onlineorder"
logger = logging.getLogger("omni.portal")


@dataclass(frozen=True)
class Offer:
    id: str                       # slug in the URL
    module: str                   # the add-on: the offer exists only where it is installed
    title: str
    items: object                 # fn(entity_id, params) -> [{id, title, subtitle, date, price, left}]
    item: object                  # fn(entity_id, item_id) -> same dict, or None
    price: object                 # fn(entity_id, item_id, quantity, data) -> Decimal (checks the choices)
    fields: tuple = ()            # extra fields: {name, label, type, required, options?, source?}
    options: object = None        # fn(entity_id, item_id, field, params) -> [{value, label}] (slots, stops…)
    hold: object = None           # fn(order, robot) -> list (reserve until payment)
    release: object = None        # fn(order, robot) -> None
    fulfil: object = None         # fn(order, robot) -> [{kind, id, label}]
    perms: tuple = ()             # rights of the technical account
    max_quantity: int = MAX_QUANTITY


OFFERS: dict[str, Offer] = {}


def offer(entity_id: int, offer_id: str) -> Offer:
    from .services import _entity
    _entity(entity_id)                                       # portal open in this entity
    o = OFFERS.get(offer_id)
    if o is None or not is_enabled(o.module, entity_id):
        raise ValidationError({"offer": ["Cette page n'est pas disponible."]})
    return o


def _when(item: dict) -> dict:
    """Date written by the server, in the entity's time zone (the browser's may differ)."""
    if "when" not in item:
        item["when"] = ""
        if item.get("date"):
            t = timezone.localtime(dt.datetime.fromisoformat(item["date"]))
            item["when"] = f"{t:%d/%m/%Y} à {t:%H:%M}"
    return item


def describe(entity_id: int, offer_id: str, params: dict) -> dict:
    from omni.core.models import Entity
    o = offer(entity_id, offer_id)
    e = Entity.objects.get(pk=entity_id)
    return {"id": o.id, "title": o.title, "entity": e.name, "currency": e.currency,
            "items": [_when(i) for i in o.items(entity_id, params)], "max_quantity": o.max_quantity,
            "fields": [dict(f) for f in o.fields]}


def options(entity_id: int, offer_id: str, item_id: str, field_name: str, params: dict) -> list:
    o = offer(entity_id, offer_id)
    if not o.options or o.item(entity_id, item_id) is None:
        return []
    return o.options(entity_id, item_id, field_name, params)


def find_or_create_contact(entity_id: int, *, name: str, email: str, phone: str):
    """The buyer's contact: the existing card when the address or number is known, else a new one."""
    from modules.contacts.models.contact import Contact
    name, email, phone = " ".join(name.split())[:200], email.strip().lower()[:254], phone.strip()[:40]
    if len(name) < 2:
        raise ValidationError({"name": ["Indiquez votre nom."]})
    if not email and len(re.sub(r"\D", "", phone)) < 8:
        raise ValidationError({"phone": ["Indiquez votre téléphone ou votre adresse électronique."]})
    if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ValidationError({"email": ["Adresse électronique invalide."]})
    qs = Contact.objects.filter(entity_id=entity_id, archived_at__isnull=True, merged_into__isnull=True)
    found = qs.filter(email__iexact=email).first() if email else None
    digits = re.sub(r"\D", "", phone)
    if found is None and len(digits) >= 8:
        found = qs.filter(phone_digits__endswith=digits[-9:]).first()
    if found:
        return found
    c = Contact(entity_id=entity_id, name=name, email=email, phone=phone, kind="person", tags=["en ligne"])
    c.refresh_search_keys()
    c.save()
    return c


def _robot(entity_id: int, o: Offer):
    from .billing import _robot as robot
    return robot(entity_id, o.perms)


@transaction.atomic
def order(entity_id: int, offer_id: str, item_id: str, data: dict) -> OnlineOrder:
    o = offer(entity_id, offer_id)
    item = o.item(entity_id, item_id)
    if item is None:
        raise ValidationError({"item": ["Ce choix n'est plus disponible."]})
    try:
        qty = int(data.get("quantity") or 1)
    except (TypeError, ValueError):
        qty = 0
    if not 1 <= qty <= o.max_quantity:
        raise ValidationError({"quantity": [f"Entre 1 et {o.max_quantity}."]})
    extra = {}
    for f in o.fields:
        value = str(data.get(f["name"], "") or "").strip()[:200]
        if f.get("required") and not value:
            raise ValidationError({f["name"]: [f"« {f['label']} » est obligatoire."]})
        extra[f["name"]] = value
    amount = Decimal(o.price(entity_id, item_id, qty, extra))
    contact = find_or_create_contact(entity_id, name=str(data.get("name", "")), email=str(data.get("email", "")),
                                     phone=str(data.get("phone", "")))
    od = OnlineOrder(token=uuid.uuid4(), entity_id=entity_id, offer=o.id, item_ref=str(item_id),
                     title=str(item["title"])[:200], quantity=qty, amount=amount, contact=contact, data=extra,
                     expires_at=timezone.now() + dt.timedelta(minutes=HOLD_MINUTES))
    od.save()
    robot = _robot(entity_id, o)
    if o.hold:
        od.held = o.hold(od, robot) or []
        od.save(update_fields=["held"])
    audit.log(actor=None, action="portal.order", obj=contact, entity_id=entity_id,
              data={"order": str(od.token), "offer": o.id, "amount": str(amount)})
    if amount == 0:
        _fulfil(od, robot)
    return od


def _fulfil(od: OnlineOrder, robot) -> None:
    o = OFFERS[od.offer]
    try:
        with transaction.atomic():
            od.records = o.fulfil(od, robot) if o.fulfil else []
            od.status, od.paid_at, od.message = "paid", timezone.now(), ""
            od.save(update_fields=["records", "status", "paid_at", "message"])
    except ValidationError as e:
        od.status, od.message = "failed", " ".join(e.messages)[:300]
        od.save(update_fields=["status", "message"])
        logger.warning("order %s paid but not fulfilled: %s", od.token, od.message)
        return
    transaction.on_commit(lambda: _tell(od))


def _tell(od: OnlineOrder) -> None:
    lines = "\n".join(f"- {r['label']}" for r in od.records)
    text = f"{od.entity.name} : votre commande « {od.title} » est confirmée.\n{lines}"
    c = od.contact
    if c.email:
        send_mail(subject=f"Confirmation — {od.title}", message=text, from_email=None, recipient_list=[c.email],
                  fail_silently=True)
    elif c.phone and is_enabled("notifications_sms_whatsapp", od.entity_id):
        from addons.notifications_sms_whatsapp import services as sms
        try:
            sms.send(entity_id=od.entity_id, phone=c.phone, body=text[:480], source="portal")
        except ValidationError:
            pass


def by_token(token) -> OnlineOrder:
    od = OnlineOrder.objects.select_related("entity", "contact").filter(token=token).first()
    if od is None:
        raise ValidationError({"order": ["Commande inconnue."]})
    return od


def expire_old() -> int:
    """Orders not paid in time give back what they held (seat, slot)."""
    n = 0
    for od in OnlineOrder.objects.filter(status="pending", expires_at__lt=timezone.now()):
        o = OFFERS.get(od.offer)
        if o and o.release:
            try:
                o.release(od, _robot(od.entity_id, o))
            except Exception:  # noqa: BLE001
                logger.exception("order %s: release failed", od.token)
        od.status = "expired"
        od.save(update_fields=["status"])
        n += 1
    return n


def pay_url(od: OnlineOrder) -> str:
    from addons.payments_mobile_money import services as mm

    from .billing import payment_for
    return mm.web_url(mm.link_for_customer(payment_for(od.contact, KIND, od)))


def register() -> None:
    from .billing import PAYABLES, Payable

    def settle(od, p, robot):
        _fulfil(od, _robot(od.entity_id, OFFERS[od.offer]))

    PAYABLES[KIND] = Payable(source="portal_order", due=lambda od: od.amount if od.status in ("pending", "expired")
                             else None, label=lambda od: f"{od.title} ×{od.quantity}", settle=settle)
