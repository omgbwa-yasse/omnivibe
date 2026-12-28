"""Block « class_schedule »: group classes of the coming days (module Salle de sport) and booking by the visitor,
recognised by email or phone; the module checks the rights (active subscription or membership, RG03) and puts the
visitor on the waiting list when the class is full."""

import datetime as dt

from django.utils import timezone

from modules.gym import services as gs
from modules.gym.models import GymClass
from modules.website import blocks as B
from omni.sector import RuleError


def _row(c) -> str:
    left = max(0, c.capacity - c.bookings.filter(state="booked").count())
    return (
        f"<tr><td>{timezone.localtime(c.start):%d/%m %H:%M}</td><td>{B.e(c.name)}</td><td>{B.e(c.coach)}</td>"
        f"<td>{c.duration_minutes} min</td><td>{left}</td></tr>"
    )


def render(d, ctx):
    eid = ctx["site"].entity_id
    st = (ctx.get("action_state") or {}).get("class_book") or {}
    now = timezone.now()
    items = list(
        GymClass.objects.filter(
            entity_id=eid, cancelled=False, start__gte=now, start__lte=now + dt.timedelta(days=int(d.get("days") or 7))
        )
        .select_related("coach")
        .order_by("start")[:60]
    )
    if not items:
        return B.heading(d) + '<p class="muted">Aucun cours programmé.</p>'
    opts = [(str(c.pk), f"{timezone.localtime(c.start):%d/%m %H:%M} — {c.name}") for c in items]
    form = B.post_form(
        ctx,
        "class_book",
        B.select("gym_class", "Cours", opts)
        + B.field("name", "Nom", required=True)
        + B.field("phone", "Téléphone de votre abonnement", "tel", True)
        + B.field("email", "Email", "email"),
        "Réserver ma place",
    )
    table = (
        '<table class="omni"><thead><tr><th>Quand</th><th>Cours</th><th>Coach</th><th>Durée</th><th>Places</th>'
        f"</tr></thead><tbody>{''.join(_row(c) for c in items)}</tbody></table>"
    )
    return B.heading(d) + table + B.flash(ctx, "class_book") + ("" if st.get("message") else form)


def on_book(site, request, ctx):
    from modules.website.services import contact_for, visitor

    v = visitor(request, required=("name", "phone"))
    gc = GymClass.objects.filter(entity_id=site.entity_id, pk=int(request.POST.get("gym_class") or 0)).first()
    if gc is None:
        raise RuleError("RG01", "Choisissez un cours.")
    contact = contact_for(entity_id=site.entity_id, name=v["name"], email=v["email"], phone=v["phone"])
    b = gs.book_class(gym_class=gc, contact=contact)
    where = "Place réservée" if b.state == "booked" else "Cours complet : vous êtes sur la liste d'attente"
    return {"message": f"{where} — **{gc.name}** le {timezone.localtime(gc.start):%d/%m à %H:%M}."}


B.register(
    B.BlockType(
        "class_schedule",
        "Planning des cours",
        {"title": "text", "days": "int"},
        render,
        "Sport",
        addon="website_gym",
        sample={"title": "Planning de la semaine", "days": 7},
    )
)
B.register_action("class_book", on_book)
