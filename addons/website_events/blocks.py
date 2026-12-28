"""Block « events »: upcoming events on sale with their ticket types and the places left; the registration
sells tickets through module 59 (sale period, quotas and capacity rules apply) and shows the ticket codes."""

from django.utils import timezone

from modules.events import services as ev
from modules.events.models import Event, Ticket, TicketType
from modules.website import blocks as B
from omni.core.settings import get_setting
from omni.sector import RuleError


def _only(qs, d):
    """Events of this site only: the entity's events whose venue contains the block's « venue » (comma = or)."""
    words = [w.strip() for w in (d.get("venue") or "").split(",") if w.strip()]
    if not words:
        return qs
    from django.db.models import Q

    cond = Q()
    for w in words:
        cond |= Q(venue__icontains=w)
    return qs.filter(cond)


def _left(tt):
    return max(0, tt.quota - tt.tickets.exclude(state="void").count())


def render(d, ctx):
    eid = ctx["site"].entity_id
    st = (ctx.get("action_state") or {}).get("register_event") or {}
    events = list(
        _only(Event.objects.filter(entity_id=eid, state="published", end__gte=timezone.now()), d).order_by("start")[
            : int(d.get("count") or 10)
        ]
    )
    if not events:
        return B.heading(d) + '<p class="muted">Aucun événement à venir pour le moment.</p>'
    cards = []
    for e in events:
        types = list(TicketType.objects.filter(event=e))
        opts = [
            (str(t.pk), f"{t.name} — {B.money_text(t.price) if t.price else 'gratuit'} ({_left(t)} places)")
            for t in types
            if _left(t) > 0
        ]
        form = (
            B.post_form(
                ctx,
                "register_event",
                B.select("ticket_type", "Billet", opts)
                + B.field("quantity", "Nombre", "number", True, "1", ' min="1" max="100"')
                + B.field("name", "Nom", required=True)
                + B.field("email", "Email", "email")
                + B.field("phone", "Téléphone", "tel", True),
                d.get("button_label") or "S'inscrire",
            )
            if opts
            else '<p class="muted">Complet</p>'
        )
        mine = st.get("event") == e.pk
        if d.get("link") and opts:
            form = f'<a class="btn" href="{B.e(d["link"])}">{B.e(d.get("button_label") or "S’inscrire")}</a>'
        elif opts and not mine:
            label = B.e(d.get("button_label") or "S’inscrire")
            form = f'<details><summary class="btn">{label}</summary>{form}</details>'
        cards.append(
            f'<div class="card"><h3>{B.e(e.name)}</h3><p>{B.icon("calendar", 16)} '
            f"{timezone.localtime(e.start):%d/%m/%Y %H:%M} · "
            f"{B.icon('map-pin', 16)} {B.e(e.venue)}</p>{B.flash(ctx, 'register_event') if mine else ''}"
            f"{'' if mine and st.get('message') else form}</div>"
        )
    return (
        B.heading(d)
        + (B.flash(ctx, "register_event") if st and not st.get("event") else "")
        + '<div class="grid g2">'
        + "".join(cards)
        + "</div>"
    )


def on_register(site, request, ctx):
    from modules.website.services import contact_for, visitor

    eid, p = site.entity_id, request.POST
    v = visitor(request, required=("name", "phone"))
    tt = (
        TicketType.objects.filter(event__entity_id=eid, pk=int(p.get("ticket_type") or 0))
        .select_related("event")
        .first()
    )
    if tt is None:
        raise RuleError("RG01", "Choisissez un billet.")
    q = int(p.get("quantity") or 1)
    limit = int(get_setting("website_events", "max_tickets", entity=eid) or 10)
    if not 1 <= q <= limit:
        raise RuleError("RG02", f"De 1 à {limit} billets par inscription.", "quantity")
    tickets = ev.sell_tickets(
        ticket_type=tt, quantity=q, buyer=contact_for(entity_id=eid, name=v["name"], email=v["email"], phone=v["phone"])
    )
    codes = ", ".join(t.code for t in tickets)
    return {
        "event": tt.event_id,
        "message": f"Inscription confirmée pour **{tt.event.name}** ({q} × {tt.name}). "
        f"Codes à présenter à l'entrée : **{codes}**.",
    }


B.register(
    B.BlockType(
        "events",
        "Événements et inscriptions",
        {"title": "text", "count": "int", "venue": "text", "button_label": "text", "link": "url"},
        render,
        "Événements",
        addon="website_events",
        sample={"title": "Prochains événements"},
    )
)
B.register_action("register_event", on_register)
_ = Ticket


MONTHS = [
    "janvier",
    "février",
    "mars",
    "avril",
    "mai",
    "juin",
    "juillet",
    "août",
    "septembre",
    "octobre",
    "novembre",
    "décembre",
]


def calendar(d, ctx):
    """Month grid of the published events (module Événementiel); ?month=YYYY-MM moves between months; each event
    links to the page holding the « events » block (d.link) where the visitor registers."""
    import calendar as cal
    import datetime as dt

    today = timezone.localdate()
    try:
        y, m = (int(x) for x in (ctx["request"].GET.get("month") or "").split("-"))
        first = dt.date(y, m, 1)
    except ValueError:
        first = today.replace(day=1)
        # nothing this month: open on the month of the next event rather than on an empty grid
        nxt = _only(Event.objects.filter(entity_id=ctx["site"].entity_id, state="published", end__date__gte=today), d)
        nxt = nxt.order_by("start").first()
        if nxt and timezone.localtime(nxt.start).date() > today.replace(day=cal.monthrange(today.year, today.month)[1]):
            first = timezone.localtime(nxt.start).date().replace(day=1)
    last = first.replace(day=cal.monthrange(first.year, first.month)[1])
    events = _only(
        Event.objects.filter(
            entity_id=ctx["site"].entity_id, state="published", start__date__lte=last, end__date__gte=first
        ),
        d,
    ).order_by("start")
    by_day: dict[dt.date, list] = {}
    for ev_ in events:
        day = max(timezone.localtime(ev_.start).date(), first)
        end = min(timezone.localtime(ev_.end).date(), last)
        while day <= end:
            by_day.setdefault(day, []).append(ev_)
            day += dt.timedelta(days=1)
    link = d.get("link") or ""
    weeks = []
    for week in cal.Calendar(firstweekday=0).monthdatescalendar(first.year, first.month):
        tds = []
        for day in week:
            items = "".join(
                f'<a class="ev" href="{B.e(link) or "#"}" title="{B.e(x.name)} — {B.e(x.venue)}">'
                f"{timezone.localtime(x.start):%H:%M} {B.e(x.name)}</a>"
                for x in by_day.get(day, [])
            )
            off = ' class="off"' if day.month != first.month else ""
            tds.append(f"<td{off}><strong>{day.day}</strong>{items}</td>")
        weeks.append("<tr>" + "".join(tds) + "</tr>")
    prev_m = (first - dt.timedelta(days=1)).strftime("%Y-%m")
    next_m = (last + dt.timedelta(days=1)).strftime("%Y-%m")
    base = f"{ctx['base']}{B.e(ctx['path'])}"
    nav = (
        f'<div class="cal-nav"><a href="{base}?month={prev_m}">{B.icon("chevron-left", 16)} Mois précédent</a>'
        f"<strong>{MONTHS[first.month - 1].capitalize()} {first.year}</strong>"
        f'<a href="{base}?month={next_m}">Mois suivant {B.icon("chevron-right", 16)}</a></div>'
    )
    head = "".join(f"<th>{x}</th>" for x in ("Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"))
    return (
        B.heading(d) + nav + f'<table class="cal"><thead><tr>{head}</tr></thead><tbody>{"".join(weeks)}</tbody></table>'
    )


B.register(
    B.BlockType(
        "events_calendar",
        "Calendrier des événements",
        {"title": "text", "link": "url", "venue": "text"},
        calendar,
        "Événements",
        addon="website_events",
        sample={"title": "Agenda", "link": "/evenements"},
    )
)
