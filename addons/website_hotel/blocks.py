"""Block « room_booking »: arrival / departure / guests (GET, same page) → room types still free with the price of
the stay → booking through module 52 Hôtel (`reserve`: capacity RG01, availability RG02, channel « website »)."""

import datetime as dt

from django.utils import timezone

from modules.hotel import services as h
from modules.hotel.models import RoomType
from modules.website import blocks as B
from omni.sector import RuleError


def _dates(g):
    try:
        a, d = dt.date.fromisoformat(g.get("arrival", "")), dt.date.fromisoformat(g.get("departure", ""))
    except ValueError:
        return None, None
    return (a, d) if d > a >= timezone.localdate() else (None, None)


def render(d, ctx):
    g, eid = ctx["request"].GET, ctx["site"].entity_id
    if ((ctx.get("action_state") or {}).get("hotel_book") or {}).get("message"):
        return B.heading(d) + B.flash(ctx, "hotel_book")
    today = timezone.localdate()
    pick = (
        f'<form class="omni-form" method="get" action="{ctx["base"]}{B.e(ctx["path"])}">'
        + B.field("arrival", "Arrivée", "date", True, g.get("arrival", ""), f' min="{today}"')
        + B.field("departure", "Départ", "date", True, g.get("departure", ""), f' min="{today}"')
        + B.field("guests", "Personnes", "number", True, g.get("guests", "2"), ' min="1" max="20"')
        + '<button type="submit">Voir les disponibilités</button></form>'
    )
    out = B.heading(d) + B.md(d.get("intro", "")) + B.flash(ctx, "hotel_book") + pick
    arrival, departure = _dates(g)
    if not arrival:
        return out
    guests = int(g.get("guests") or 1)
    nights = (departure - arrival).days
    rows = [
        t
        for t in RoomType.objects.filter(entity_id=eid)
        if t.capacity >= guests and h.free_rooms_count(t, arrival, departure) > 0
    ]
    if not rows:
        return out + '<p class="muted">Aucune chambre libre pour ces dates.</p>'
    opts = [(str(t.pk), f"{t.name} — {B.money_text(t.nightly_rate * nights)} pour {nights} nuit(s)") for t in rows]
    inner = (
        f'<input type="hidden" name="arrival" value="{arrival}"><input type="hidden" name="departure" '
        f'value="{departure}"><input type="hidden" name="guests" value="{guests}">'
        + B.select("room_type", "Chambre", opts)
        + B.field("name", "Nom", required=True)
        + B.field("email", "Email", "email")
        + B.field("phone", "Téléphone", "tel", True)
    )
    return out + B.post_form(ctx, "hotel_book", inner, d.get("button_label") or "Réserver")


def on_book(site, request, ctx):
    from modules.website.services import contact_for, visitor

    v = visitor(request, required=("name", "phone"))
    arrival, departure = _dates(request.POST)
    t = RoomType.objects.filter(entity_id=site.entity_id, pk=int(request.POST.get("room_type") or 0)).first()
    if t is None or not arrival:
        raise RuleError("RG01", "Choisissez des dates et une chambre.")
    guest = contact_for(entity_id=site.entity_id, name=v["name"], email=v["email"], phone=v["phone"])
    res = h.reserve(
        guest=guest,
        room_type=t,
        arrival=arrival,
        departure=departure,
        adults=int(request.POST.get("guests") or 1),
        channel="website",
    )
    return {
        "message": f"Réservation **{res.number}** enregistrée : {t.name}, du {arrival:%d/%m/%Y} au "
        f"{departure:%d/%m/%Y}."
    }


B.register(
    B.BlockType(
        "room_booking",
        "Réservation de chambre",
        {"title": "text", "intro": "rich", "button_label": "text"},
        render,
        "Réservation",
        addon="website_hotel",
        sample={"title": "Réserver votre séjour"},
    )
)
B.register_action("hotel_book", on_book)
