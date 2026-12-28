"""Block « membership_join »: membership categories with their dues; joining through module Adhésions (`join`:
one membership per contact RG01, age limits RG02). The dues are paid at the desk or online (website_payments)."""

import datetime as dt

from modules.memberships import services as ms
from modules.memberships.models import MembershipCategory
from modules.website import blocks as B
from omni.sector import RuleError


def render(d, ctx):
    eid = ctx["site"].entity_id
    if ((ctx.get("action_state") or {}).get("join") or {}).get("message"):
        return B.heading(d) + B.flash(ctx, "join")
    cats = list(MembershipCategory.objects.filter(entity_id=eid))
    if not cats:
        return B.heading(d) + '<p class="muted">Adhésion : créez des catégories dans le module Adhésions.</p>'
    opts = [(str(c.pk), f"{c.name} — {B.money_text(c.dues_amount)} / {c.period_months} mois") for c in cats]
    inner = (
        B.select("category", "Formule", opts)
        + B.field("name", "Nom complet", required=True)
        + B.field("email", "Email", "email")
        + B.field("phone", "Téléphone", "tel", True)
        + B.field("birth_date", "Date de naissance", "date")
    )
    return (
        B.heading(d)
        + B.md(d.get("text", ""))
        + B.flash(ctx, "join")
        + B.post_form(ctx, "join", inner, d.get("button_label") or "Adhérer")
    )


def on_join(site, request, ctx):
    from modules.website.services import contact_for, visitor

    v = visitor(request, required=("name", "phone"))
    cat = MembershipCategory.objects.filter(entity_id=site.entity_id, pk=int(request.POST.get("category") or 0)).first()
    if cat is None:
        raise RuleError("RG01", "Choisissez une formule.")
    try:
        birth = dt.date.fromisoformat(request.POST.get("birth_date") or "")
    except ValueError:
        birth = None
    contact = contact_for(entity_id=site.entity_id, name=v["name"], email=v["email"], phone=v["phone"])
    m = ms.join(contact=contact, category=cat, birth_date=birth)
    line = B.after_order("memberships.dues", m, cat.dues_amount, ctx) if cat.dues_amount else ""
    return {
        "message": f"Bienvenue ! Votre numéro d'adhérent : **{m.number}**. Cotisation : "
        f"{B.money_text(cat.dues_amount)}." + line
    }


B.register(
    B.BlockType(
        "membership_join",
        "Adhésion en ligne",
        {"title": "text", "text": "rich", "button_label": "text"},
        render,
        "Adhésion",
        addon="website_memberships",
        sample={"title": "Devenir membre"},
    )
)
B.register_action("join", on_join)
