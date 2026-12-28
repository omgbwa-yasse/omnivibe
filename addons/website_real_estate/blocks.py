"""Block « property_listings »: published listings of the agency (filters: sale / rental, type, city) and a visit
request per listing, which opens a buyer or tenant lead and a planned visit in module Agence immobilière."""

import datetime as dt

from django.utils import timezone

from modules.real_estate_agency.models import PROPERTY, Lead, Listing, Visit
from modules.website import blocks as B
from omni.sector import RuleError

TYPES = dict(PROPERTY)


def _facts(li) -> str:
    parts = [
        str(TYPES.get(li.property_type, "")),
        li.city,
        f"{li.surface:g} m²" if li.surface else "",
        f"{li.rooms} pièces" if li.rooms else "",
    ]
    return " · ".join(x for x in parts if x)


def render(d, ctx):
    g, eid = ctx["request"].GET, ctx["site"].entity_id
    st = (ctx.get("action_state") or {}).get("visit_request") or {}
    qs = Listing.objects.filter(entity_id=eid, published=True, archived_at__isnull=True).select_related("mandate")
    kind = g.get("kind") or d.get("kind") or ""
    if kind in ("sale", "rental"):
        qs = qs.filter(mandate__kind=kind)
    if g.get("type") in TYPES:
        qs = qs.filter(property_type=g["type"])
    if g.get("city"):
        qs = qs.filter(city__icontains=g["city"][:60])
    items = list(qs.order_by("-id")[: int(d.get("count") or 24)])
    filters = (
        f'<form class="omni-form" method="get" action="{ctx["base"]}{B.e(ctx["path"])}">'
        + B.select("kind", "Transaction", [("", "Toutes"), ("sale", "Vente"), ("rental", "Location")], False, kind)
        + B.select("type", "Type", [("", "Tous")] + [(k, str(v)) for k, v in PROPERTY], False, g.get("type", ""))
        + B.field("city", "Ville", value=g.get("city", ""))
        + '<button type="submit">Filtrer</button></form>'
    )
    if not items:
        return B.heading(d) + filters + '<p class="muted">Aucune annonce ne correspond.</p>'
    cards = []
    for li in items:
        mine = st.get("listing") == li.pk
        form = B.post_form(
            ctx,
            "visit_request",
            f'<input type="hidden" name="listing" value="{li.pk}">'
            + B.field("name", "Nom", required=True)
            + B.field("phone", "Téléphone", "tel", True)
            + B.field("email", "Email", "email")
            + B.field("when", "Date souhaitée", "datetime-local")
            + B.field("notes", "Message", "textarea"),
            "Demander une visite",
        )
        per = " / mois" if li.mandate.kind == "rental" else ""
        body = "" if mine and st.get("message") else form
        cards.append(
            f'<div class="card"><h3>{B.e(li.title)}</h3><p class="muted">{B.e(_facts(li))}</p>'
            f'<p class="amount">{B.money_text(li.price)}{per}</p>{B.md(li.description[:600])}'
            f"{B.flash(ctx, 'visit_request') if mine else ''}"
            f"<details><summary>Visiter ce bien</summary>{body}</details></div>"
        )
    return B.heading(d) + filters + '<div class="grid g2">' + "".join(cards) + "</div>"


def on_visit(site, request, ctx):
    from modules.website.services import contact_for, visitor

    v = visitor(request, required=("name", "phone"))
    li = (
        Listing.objects.filter(entity_id=site.entity_id, pk=int(request.POST.get("listing") or 0), published=True)
        .select_related("mandate")
        .first()
    )
    if li is None:
        raise RuleError("RG01", "Annonce introuvable.")
    try:
        when = dt.datetime.fromisoformat(request.POST.get("when") or "")
        when = timezone.make_aware(when) if timezone.is_naive(when) else when
    except ValueError:
        when = timezone.now() + dt.timedelta(days=2)
    if when < timezone.now():
        raise RuleError("RG02", "Choisissez une date à venir.", "when")
    c = contact_for(entity_id=site.entity_id, name=v["name"], email=v["email"], phone=v["phone"])
    Lead.objects.create(
        entity_id=site.entity_id,
        contact=c,
        kind=li.mandate.kind,
        property_type=li.property_type,
        city=li.city,
        notes=f"Site web — {li.title}\n{v['notes']}"[:2000],
    )
    Visit.objects.create(entity_id=site.entity_id, listing=li, visitor=c, scheduled_at=when, feedback=v["notes"][:1000])
    return {"listing": li.pk, "message": "Merci ! Un conseiller vous rappelle pour confirmer la visite."}


B.register(
    B.BlockType(
        "property_listings",
        "Annonces immobilières",
        {"title": "text", "kind": ("", "sale", "rental"), "count": "int"},
        render,
        "Immobilier",
        addon="website_real_estate",
        sample={"title": "Nos biens"},
    )
)
B.register_action("visit_request", on_visit)
