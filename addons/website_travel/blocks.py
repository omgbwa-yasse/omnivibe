"""Block « travel_packages »: package templates of module Agence de voyage (destination, nights, price per
person) and a booking request that opens a travel file with the package's components for the traveller."""

import datetime as dt

from django.utils import timezone

from modules.travel_agency import services as ta
from modules.travel_agency.models import TravelPackage
from modules.website import blocks as B
from omni.sector import RuleError


def _card(p, ctx, st) -> str:
    mine = st.get("package") == p.pk
    form = B.post_form(
        ctx,
        "travel_request",
        f'<input type="hidden" name="package" value="{p.pk}">'
        + B.field("departure_date", "Date de départ", "date", True, extra=f' min="{timezone.localdate()}"')
        + B.field("name", "Nom", required=True)
        + B.field("phone", "Téléphone", "tel", True)
        + B.field("email", "Email", "email"),
        "Demander ce voyage",
    )
    body = "" if mine and st.get("message") else form
    return (
        f'<div class="card"><h3>{B.e(p.name)}</h3><p class="muted">{B.icon("plane", 16)} '
        f"{B.e(p.destination)} · {p.nights} nuits</p>"
        f'<p class="amount">{B.money_text(p.price_per_person)}<small> / personne</small></p>'
        f"{B.flash(ctx, 'travel_request') if mine else ''}<details><summary>Réserver</summary>{body}</details></div>"
    )


def render(d, ctx):
    st = (ctx.get("action_state") or {}).get("travel_request") or {}
    items = list(TravelPackage.objects.filter(entity_id=ctx["site"].entity_id)[: int(d.get("count") or 12)])
    if not items:
        return B.heading(d) + '<p class="muted">Aucun forfait pour le moment.</p>'
    return (
        B.heading(d)
        + B.md(d.get("intro", ""))
        + '<div class="grid g3">'
        + "".join(_card(p, ctx, st) for p in items)
        + "</div>"
    )


def on_request(site, request, ctx):
    from modules.website.services import contact_for, visitor

    v = visitor(request, required=("name", "phone"))
    p = TravelPackage.objects.filter(entity_id=site.entity_id, pk=int(request.POST.get("package") or 0)).first()
    try:
        dep = dt.date.fromisoformat(request.POST.get("departure_date") or "")
    except ValueError:
        dep = None
    if p is None or dep is None or dep < timezone.localdate():
        raise RuleError("RG01", "Choisissez un forfait et une date de départ à venir.")
    c = contact_for(entity_id=site.entity_id, name=v["name"], email=v["email"], phone=v["phone"])
    f = ta.open_file(
        customer=c,
        destination=p.destination,
        departure_date=dep,
        return_date=dep + dt.timedelta(days=p.nights),
        package=p,
    )
    return {
        "package": p.pk,
        "message": f"Demande enregistrée (dossier **{f.number}**). Un conseiller vous contacte "
        f"pour confirmer et vous envoyer le devis.",
    }


B.register(
    B.BlockType(
        "travel_packages",
        "Voyages et forfaits",
        {"title": "text", "intro": "rich", "count": "int"},
        render,
        "Voyage",
        addon="website_travel",
        sample={"title": "Nos voyages"},
    )
)
B.register_action("travel_request", on_request)
