"""Block « newsletter »: subscribes the visitor to a mailing list of module 24 (marketing.subscribe keeps the
consent date; an unsubscribed address that subscribes again is reactivated). Consent box required."""

from modules.marketing import services as mk
from modules.marketing.models import MailingList
from modules.website import blocks as B
from omni.sector import RuleError


def render(d, ctx):
    st = (ctx.get("action_state") or {}).get("newsletter") or {}
    lst = MailingList.objects.filter(
        entity_id=ctx["site"].entity_id, code=d.get("list") or "newsletter", is_active=True
    ).first()
    if lst is None:
        return (
            B.heading(d) + '<p class="muted">Newsletter : créez une liste de diffusion (module Marketing) et '
            "indiquez son code.</p>"
        )
    if st.get("message"):
        return B.heading(d) + B.flash(ctx, "newsletter")
    inner = (
        f'<input type="hidden" name="list" value="{B.e(lst.code)}">'
        + B.field("email", "Email", "email", True)
        + B.field("name", "Prénom")
        + '<label class="omni-consent"><input type="checkbox" name="consent" value="1" '
        "required> J'accepte de recevoir les messages et je peux me désinscrire à tout moment.</label>"
    )
    return (
        B.heading(d)
        + B.md(d.get("text", ""))
        + B.flash(ctx, "newsletter")
        + B.post_form(ctx, "newsletter", inner, d.get("button_label") or "Je m'inscris")
    )


def on_subscribe(site, request, ctx):
    p = request.POST
    if p.get("consent") != "1":
        raise RuleError("RG01", "Cochez la case de consentement.", "consent")
    if "@" not in p.get("email", ""):
        raise RuleError("RG01", "Indiquez un email valide.", "email")
    mk.subscribe(
        list_code=p.get("list", "newsletter"),
        entity_id=site.entity_id,
        email=p["email"].strip()[:254],
        name=p.get("name", "").strip()[:150],
        source=f"site:{site.code}",
    )
    return {"message": "Merci, vous êtes bien inscrit(e) !"}


B.register(
    B.BlockType(
        "newsletter",
        "Inscription à la newsletter",
        {"title": "text", "text": "rich", "list": "text", "button_label": "text"},
        render,
        "Marketing",
        addon="website_marketing",
        sample={"title": "Restez informé", "list": "newsletter"},
    )
)
B.register_action("newsletter", on_subscribe)
