"""Block « booking »: 1) the visitor picks a service, a provider and a day (GET, same page), 2) the free slots of
module 11 are listed, 3) name / email / phone books the slot (appointments.services.book: notice, availability and
overlap rules of module 11 apply). Without script."""

import datetime as dt

from django.utils import timezone

from modules.appointments import services as ap
from modules.appointments.models import BookableService, Provider
from modules.website import blocks as B
from omni.core.settings import get_setting
from omni.sector import RuleError


def _choices(eid):
    services = list(BookableService.objects.filter(entity_id=eid, is_active=True))
    providers = list(Provider.objects.filter(entity_id=eid, is_active=True).prefetch_related("services"))
    return services, providers


def render(d, ctx):
    eid, g = ctx["site"].entity_id, ctx["request"].GET
    st = (ctx.get("action_state") or {}).get("book") or {}
    if st.get("message"):
        return B.heading(d) + B.flash(ctx, "book")
    services, providers = _choices(eid)
    if not services or not providers:
        return B.heading(d) + '<p class="muted">Rendez-vous : créez des services et des prestataires actifs.</p>'
    today = timezone.localdate()
    days = int(get_setting("website_appointments", "days_ahead", entity=eid) or 30)
    sid, pid, day = g.get("service", ""), g.get("provider", ""), g.get("day", "")
    pick = (
        f'<form class="omni-form" method="get" action="{ctx["base"]}{B.e(ctx["path"])}">'
        + B.select(
            "service",
            "Service",
            [
                (str(x.pk), f"{x.name} ({x.duration_minutes} min" + (f", {B.money_text(x.price)})" if x.price else ")"))
                for x in services
            ],
            value=sid,
        )
        + B.select("provider", "Avec", [(str(p.pk), p.name) for p in providers], value=pid)
        + B.field("day", "Jour", "date", True, day, f' min="{today}" max="{today + dt.timedelta(days=days)}"')
        + '<button type="submit">Voir les créneaux</button></form>'
    )
    out = B.heading(d) + B.md(d.get("intro", "")) + B.flash(ctx, "book") + pick
    if not (sid and pid and day):
        return out
    try:
        service = BookableService.objects.get(entity_id=eid, pk=int(sid))
        provider = Provider.objects.get(entity_id=eid, pk=int(pid))
        the_day = dt.date.fromisoformat(day)
    except (ValueError, BookableService.DoesNotExist, Provider.DoesNotExist):
        return out + '<p class="omni-err">Choix invalide.</p>'
    if not provider.services.filter(pk=service.pk).exists():
        return out + '<p class="omni-err">Ce prestataire n\'assure pas ce service.</p>'
    slots = [s for s in ap.free_slots(provider=provider, service=service, day=the_day) if s > timezone.now()]
    if not slots:
        return out + '<p class="muted">Aucun créneau libre ce jour-là.</p>'
    radios = "".join(
        f'<label><input type="radio" name="start" value="{s.isoformat()}" required> '
        f"{timezone.localtime(s):%H:%M}</label>"
        for s in slots
    )
    inner = (
        f'<input type="hidden" name="service" value="{service.pk}"><input type="hidden" name="provider" '
        f'value="{provider.pk}"><div class="omni-field"><span>Créneaux libres</span><div class="slots">{radios}'
        "</div></div>"
        + B.field("name", "Nom", required=True)
        + B.field("email", "Email", "email")
        + B.field("phone", "Téléphone", "tel", True)
        + B.field("notes", "Motif ou remarque", "textarea")
    )
    return out + B.post_form(ctx, "book", inner, d.get("button_label") or "Réserver ce créneau")


def on_book(site, request, ctx):
    from modules.website.services import contact_for, visitor

    eid, p = site.entity_id, request.POST
    v = visitor(request, required=("name", "phone"))
    try:
        service = BookableService.objects.get(entity_id=eid, pk=int(p.get("service") or 0), is_active=True)
        provider = Provider.objects.get(entity_id=eid, pk=int(p.get("provider") or 0), is_active=True)
        start = dt.datetime.fromisoformat(p.get("start", ""))
    except (ValueError, BookableService.DoesNotExist, Provider.DoesNotExist):
        raise RuleError("RG01", "Choisissez un créneau.") from None
    if timezone.is_naive(start):
        start = timezone.make_aware(start)
    a = ap.book(
        provider=provider,
        service=service,
        start=start,
        notes=v["notes"],
        contact=contact_for(entity_id=eid, name=v["name"], email=v["email"], phone=v["phone"]),
    )
    return {
        "message": f"C'est noté : **{service.name}** avec {provider.name} le "
        f"{timezone.localtime(a.start):%d/%m/%Y à %H:%M}."
    }


B.register(
    B.BlockType(
        "booking",
        "Prise de rendez-vous",
        {"title": "text", "intro": "rich", "button_label": "text"},
        render,
        "Rendez-vous",
        addon="website_appointments",
        sample={"title": "Prendre rendez-vous"},
    )
)
B.register_action("book", on_book)
