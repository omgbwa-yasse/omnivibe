"""Block « cinema_program »: the coming screenings (title, time, hall, price, seats left); choosing one shows
the free seats, the visitor ticks them and books; the payment link of website_payments follows if installed."""

import datetime as dt

from django.utils import timezone

from modules.cinema import services as cin
from modules.cinema.models import Screening
from modules.website import blocks as B
from omni.sector import RuleError

from . import services as s


def _when(sc) -> str:
    return f"{timezone.localtime(sc.start):%d/%m à %H:%M}"


def _seat_picker(sc) -> str:
    free = set(cin.free_seats(sc))
    boxes = "".join(
        f'<label class="seat"><input type="checkbox" name="seats" value="{seat}"> {seat}</label>'
        for seat in cin.seat_map(sc.hall)
        if seat in free
    )
    return f'<fieldset class="seats"><legend>Places libres</legend>{boxes}</fieldset>'


def render(d, ctx):
    eid = ctx["site"].entity_id
    s.release_overdue(eid)
    if ((ctx.get("action_state") or {}).get("cinema_book") or {}).get("message"):
        return B.heading(d) + B.flash(ctx, "cinema_book")
    now = timezone.now()
    items = list(
        Screening.objects.filter(
            entity_id=eid, cancelled=False, start__gte=now, start__lte=now + dt.timedelta(days=int(d.get("days") or 7))
        )
        .select_related("show", "hall")
        .order_by("start")[:60]
    )
    if not items:
        return B.heading(d) + '<p class="muted">Aucune séance programmée.</p>'
    base = f"{ctx['base']}{B.e(ctx['path'])}"
    rows = "".join(
        f"<tr><td>{_when(sc)}</td><td><strong>{B.e(sc.show.title)}</strong> {B.e(sc.language)}"
        f"{f' · {B.e(sc.show.rating)}' if sc.show.rating else ''}</td><td>{B.e(sc.hall.name)}</td>"
        f"<td>{B.money_text(sc.price)}</td><td>{len(cin.free_seats(sc))}</td>"
        f'<td><a href="{base}?screening={sc.pk}">Réserver</a></td></tr>'
        for sc in items
    )
    out = (
        B.heading(d) + '<table class="omni"><thead><tr><th>Séance</th><th>Spectacle</th><th>Salle</th>'
        f"<th>Prix</th><th>Places</th><th></th></tr></thead><tbody>{rows}</tbody></table>"
    )
    pick = next((sc for sc in items if str(sc.pk) == ctx["request"].GET.get("screening")), None)
    if pick is None:
        return out + B.flash(ctx, "cinema_book")
    inner = (
        f'<input type="hidden" name="screening" value="{pick.pk}">'
        + _seat_picker(pick)
        + B.field("name", "Nom", required=True)
        + B.field("phone", "Téléphone", "tel", True)
        + B.field("email", "Email", "email")
    )
    return (
        out
        + f"<h3>{B.e(pick.show.title)} — {_when(pick)}</h3>"
        + B.flash(ctx, "cinema_book")
        + B.post_form(ctx, "cinema_book", inner, d.get("button_label") or "Réserver ces places", f"screening={pick.pk}")
    )


def on_book(site, request, ctx):
    from modules.website.services import contact_for, visitor

    v = visitor(request, required=("name", "phone"))
    sc = Screening.objects.filter(entity_id=site.entity_id, pk=int(request.POST.get("screening") or 0)).first()
    if sc is None:
        raise RuleError("RG03", "Séance introuvable.")
    c = contact_for(entity_id=site.entity_id, name=v["name"], email=v["email"], phone=v["phone"])
    b = s.book(site=site, screening=sc, seats=request.POST.getlist("seats"), customer=c)
    minutes = s._p("hold_minutes", site.entity_id)
    return {
        "message": f"Réservation **{b.number}** : {sc.show.title} le {_when(sc)}, places {', '.join(b.seats)}, "
        f"total {B.money_text(b.total)}. Payez dans les {minutes} minutes ou au guichet avant la "
        "séance, sinon les places sont libérées." + B.after_order("website_cinema.booking", b, b.total, ctx)
    }


B.register(
    B.BlockType(
        "cinema_program",
        "Programme et billetterie",
        {"title": "text", "days": "int", "button_label": "text"},
        render,
        "Réservation",
        addon="website_cinema",
        sample={"title": "À l'affiche", "days": 7},
    )
)
B.register_action("cinema_book", on_book)
