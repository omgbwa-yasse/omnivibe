"""Block « training_sessions »: planned and open sessions of module Centre de formation with dates, place, price
and places left; registration through `register` (waiting list when full, RG01 of the module)."""

from django.utils import timezone

from modules.training_center import services as tc
from modules.training_center.models import Registration, TrainingSession
from modules.website import blocks as B
from omni.sector import RuleError


def _left(s):
    return max(0, s.capacity - Registration.objects.filter(session=s, state="confirmed").count())


def _card(s, ctx, st) -> str:
    price = s.price if s.price is not None else getattr(s.program, "price", None)
    left = _left(s)
    mine = st.get("session") == s.pk
    form = B.post_form(
        ctx,
        "training_register",
        f'<input type="hidden" name="session" value="{s.pk}">'
        + B.field("name", "Nom", required=True)
        + B.field("email", "Email", "email")
        + B.field("phone", "Téléphone", "tel", True),
        "S'inscrire" if left else "Liste d'attente",
    )
    place = f" · {B.icon('map-pin', 16)} {B.e(s.location)}" if s.location else ""
    return (
        f'<div class="card"><h3>{B.e(s.program.title)}</h3><p class="muted">{B.icon("calendar", 16)} '
        f"{s.start_date:%d/%m/%Y} → "
        f"{s.end_date:%d/%m/%Y} · {s.program.duration_hours} h{place}</p>{B.md(s.program.objectives[:400])}"
        f"<p>{B.money_text(price) + ' · ' if price else ''}{left} place(s) restante(s)</p>"
        f"{B.flash(ctx, 'training_register') if mine else ''}{'' if mine and st.get('message') else form}</div>"
    )


def render(d, ctx):
    eid = ctx["site"].entity_id
    st = (ctx.get("action_state") or {}).get("training_register") or {}
    items = list(
        TrainingSession.objects.filter(
            entity_id=eid, state__in=["planned", "open"], start_date__gte=timezone.localdate()
        )
        .select_related("program")
        .order_by("start_date")[: int(d.get("count") or 20)]
    )
    if not items:
        return B.heading(d) + '<p class="muted">Aucune session programmée pour le moment.</p>'
    return (
        B.heading(d)
        + B.md(d.get("intro", ""))
        + '<div class="grid g2">'
        + "".join(_card(s, ctx, st) for s in items)
        + "</div>"
    )


def on_register(site, request, ctx):
    from modules.website.services import contact_for, visitor

    v = visitor(request, required=("name", "phone"))
    s = TrainingSession.objects.filter(entity_id=site.entity_id, pk=int(request.POST.get("session") or 0)).first()
    if s is None:
        raise RuleError("RG01", "Session introuvable.")
    trainee = contact_for(entity_id=site.entity_id, name=v["name"], email=v["email"], phone=v["phone"])
    reg = tc.register(session=s, trainee=trainee)
    msg = "Inscription confirmée" if reg.state == "confirmed" else "Vous êtes sur la liste d'attente"
    return {"session": s.pk, "message": f"{msg} pour **{s.program.title}** ({s.start_date:%d/%m/%Y})."}


B.register(
    B.BlockType(
        "training_sessions",
        "Formations et inscriptions",
        {"title": "text", "intro": "rich", "count": "int"},
        render,
        "Formation",
        addon="website_trainings",
        sample={"title": "Nos prochaines formations"},
    )
)
B.register_action("training_register", on_register)
