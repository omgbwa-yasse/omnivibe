"""Block « car_rental »: dates (GET) → categories still free with their quote (rental_online.offer) → booking
through rental_online.book (lead time, availability and validation rules of module Location de véhicules)."""

import datetime as dt

from django.utils import timezone

from addons.rental_online import services as ro
from modules.website import blocks as B


def _dt(raw):
    try:
        v = dt.datetime.fromisoformat(raw)
    except (TypeError, ValueError):
        return None
    return timezone.make_aware(v) if timezone.is_naive(v) else v


def render(d, ctx):
    g, eid = ctx["request"].GET, ctx["site"].entity_id
    if ((ctx.get("action_state") or {}).get("rent_car") or {}).get("message"):
        return B.heading(d) + B.flash(ctx, "rent_car")
    pick = (
        f'<form class="omni-form" method="get" action="{ctx["base"]}{B.e(ctx["path"])}">'
        + B.field("start", "Départ", "datetime-local", True, g.get("start", ""))
        + B.field("end", "Retour", "datetime-local", True, g.get("end", ""))
        + '<button type="submit">Voir les véhicules</button></form>'
    )
    out = B.heading(d) + B.md(d.get("intro", "")) + B.flash(ctx, "rent_car") + pick
    start, end = _dt(g.get("start")), _dt(g.get("end"))
    if not (start and end):
        return out
    offers = ro.offer(eid, start, end)
    if not offers:
        return out + '<p class="muted">Aucun véhicule disponible à ces dates.</p>'
    opts = [
        (
            str(o["category"]),
            f"{o['name']} ({o['seats']} places) — {B.money_text(o['total'])} pour "
            f"{o['days']} jour(s), caution {B.money_text(o['deposit'])}",
        )
        for o in offers
    ]
    inner = (
        f'<input type="hidden" name="start" value="{B.e(g.get("start"))}">'
        f'<input type="hidden" name="end" value="{B.e(g.get("end"))}">'
        + B.select("category", "Véhicule", opts)
        + B.field("name", "Nom", required=True)
        + B.field("email", "Email", "email")
        + B.field("phone", "Téléphone", "tel", True)
    )
    return out + B.post_form(ctx, "rent_car", inner, d.get("button_label") or "Réserver")


def on_rent(site, request, ctx):
    from modules.website.services import contact_for, visitor

    v = visitor(request, required=("name", "phone"))
    c = contact_for(entity_id=site.entity_id, name=v["name"], email=v["email"], phone=v["phone"])
    r = ro.book(
        c,
        {
            "start": request.POST.get("start", ""),
            "end": request.POST.get("end", ""),
            "category": request.POST.get("category"),
        },
    )
    ref = f" ({r.number})" if getattr(r, "number", "") else ""
    return {"message": f"Réservation enregistrée{ref}. Nous vous contactons pour la confirmer."}


B.register(
    B.BlockType(
        "car_rental",
        "Location de véhicules",
        {"title": "text", "intro": "rich", "button_label": "text"},
        render,
        "Réservation",
        addon="website_rental",
        sample={"title": "Louer un véhicule"},
    )
)
B.register_action("rent_car", on_rent)
