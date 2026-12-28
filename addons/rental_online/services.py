"""Online car rental.

RG01 — `offer(entity, start, end, branch)` lists the active categories with at least one free vehicle on the period
       (native `available_vehicles`) and their price (native `quote`): the same rules as at the counter.
       Public: `GET rental_online/<entity>/offer?start=&end=&branch=` for the company's website (no personal data).
RG02 — a customer signed in on the portal books a category: a native reservation, channel "online", status pending
       (confirmed by the branch, which checks the driver), price quoted by the module; start at least P01 hours (4)
       from now, end after start.
RG03 — the portal lists the customer's reservations with their status; a pending one can be cancelled there.
"""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.utils import timezone

from omni.core import audit
from omni.core.activation import is_enabled
from omni.core.settings import get_setting
from omni.sector import emit

from .models import OnlineReservation

FORM = "rental_booking"
KIND = "omni_vehicle_rental.reservation"


def _lead(entity_id) -> int:
    try:
        return int(get_setting("rental_online", "min_hours", entity=entity_id) or 4)
    except Exception:  # noqa: BLE001
        return 4


def offer(entity_id: int, start: dt.datetime, end: dt.datetime, branch_id=None) -> list[dict]:
    from modules.vehicle_rental import services as vr
    from modules.vehicle_rental.models import Category
    if not start or not end or end <= start:
        return []
    out = []
    for c in Category.objects.filter(entity_id=entity_id, is_active=True, archived_at__isnull=True):
        if not vr.available_vehicles(entity_id=entity_id, category_id=c.pk, start=start, end=end, branch_id=branch_id):
            continue
        q = vr.quote(category=c, start=start, end=end, branch_out_id=branch_id, branch_in_id=branch_id)
        out.append({"category": c.pk, "name": c.name, "seats": c.seats, "days": q["days"], "total": str(q["total"]),
                    "deposit": str(q["deposit"]), "km_per_day": c.km_per_day})
    return out


def book(contact, data: dict):
    from modules.vehicle_rental import services as vr
    from modules.vehicle_rental.models import Branch, Category, Reservation
    try:
        start, end = dt.datetime.fromisoformat(data["start"]), dt.datetime.fromisoformat(data["end"])
    except (KeyError, ValueError) as e:
        raise ValidationError({"start": ["Indiquez les dates de départ et de retour."]}) from e
    tz = timezone.get_current_timezone()
    start, end = [x if timezone.is_aware(x) else x.replace(tzinfo=tz) for x in (start, end)]
    if start < timezone.now() + dt.timedelta(hours=_lead(contact.entity_id)) or end <= start:
        raise ValidationError({"start": ["Ces dates ne sont pas possibles."]})
    cat = Category.objects.filter(entity_id=contact.entity_id, pk=data.get("category"), is_active=True).first()
    branch = Branch.objects.filter(entity_id=contact.entity_id, pk=data.get("branch")).first() if data.get("branch") else None
    if cat is None:
        raise ValidationError({"category": ["Choisissez une catégorie."]})
    if not vr.available_vehicles(entity_id=contact.entity_id, category_id=cat.pk, start=start, end=end,
                                 branch_id=branch.pk if branch else None):
        raise ValidationError({"category": ["Plus de véhicule libre dans cette catégorie à ces dates."]})
    r = Reservation(entity_id=contact.entity_id, customer=contact, category=cat, start=start, end=end, channel="online",
                    branch_out=branch, branch_in=branch)
    vr.validate_reservation(r)
    r.save()
    q = vr.quote(category=cat, start=start, end=end, branch_out_id=r.branch_out_id, branch_in_id=r.branch_in_id)
    OnlineReservation.objects.create(entity_id=r.entity_id, reservation=r, contact=contact,
                                     quote={k: str(v) for k, v in q.items()})
    audit.log(actor=None, action="portal.rental_booking", obj=r, entity_id=r.entity_id, data={"contact": str(contact.pk)})
    emit("rental_online.booked", r, category=cat.name, total=str(q["total"]))
    return r


def _choices(contact) -> dict:
    from modules.vehicle_rental.models import Branch, Category
    return {"category": [{"value": str(c.pk), "label": f"{c.name} ({c.seats} places)"} for c in
                         Category.objects.filter(entity_id=contact.entity_id, is_active=True, archived_at__isnull=True)],
            "branch": [{"value": str(b.pk), "label": b.name} for b in
                       Branch.objects.filter(entity_id=contact.entity_id, is_active=True, archived_at__isnull=True)]}


def _submit(contact, data: dict) -> str:
    r = book(contact, data)
    return f"Réservation enregistrée ({r.quoted_amount}) : l'agence la confirme rapidement."


def section(contact) -> list[dict]:
    from modules.vehicle_rental.models import Reservation
    if not is_enabled("rental_online", contact.entity_id):
        return []
    rows = [{"id": str(r.pk), "title": f"{r.category.name} — {timezone.localtime(r.start):%d/%m %H:%M} → "
             f"{timezone.localtime(r.end):%d/%m %H:%M}", "ref": r.number, "status": r.get_status_display(),
             "date": r.start.isoformat(), "amount": str(r.quoted_amount), "files": []}
            for r in Reservation.objects.filter(entity_id=contact.entity_id, customer=contact).order_by("-start")[:20]]
    return [{"module": "vehicle_rental", "kind": KIND, "title": "Mes locations", "rows": rows, "forms": [FORM]}]


def register() -> None:
    from addons.portal import services as portal
    from addons.portal.forms import FORMS, PortalForm
    FORMS[FORM] = PortalForm(
        id=FORM, title="Réserver un véhicule", choices=_choices, submit=_submit,
        available=lambda c: is_enabled("rental_online", c.entity_id),
        fields=[{"name": "category", "label": "Catégorie", "type": "select", "required": True},
                {"name": "branch", "label": "Agence de départ et de retour", "type": "select"},
                {"name": "start", "label": "Départ (AAAA-MM-JJ HH:MM)", "type": "text", "required": True},
                {"name": "end", "label": "Retour (AAAA-MM-JJ HH:MM)", "type": "text", "required": True}])
    if section not in portal.SECTIONS:
        portal.SECTIONS.append(section)
    portal.HIDDEN_KINDS.add(KIND)
