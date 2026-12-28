"""Block « support_request »: a visitor describes a problem; a ticket is opened in module Assistance by the site's
technical account (right helpdesk.submit only), with the visitor's contact details in the description, so the
numbering, priority and due dates of the module apply. The visitor gets the ticket number."""

from modules.helpdesk.services.tickets import create_ticket
from modules.website import blocks as B
from omni.sector import RuleError


def render(d, ctx):
    if ((ctx.get("action_state") or {}).get("support") or {}).get("message"):
        return B.heading(d) + B.flash(ctx, "support")
    inner = (
        B.field("title", "Objet", required=True)
        + B.field("description", "Décrivez le problème", "textarea", True)
        + B.field("name", "Nom", required=True)
        + B.field("email", "Email", "email")
        + B.field("phone", "Téléphone", "tel")
    )
    return (
        B.heading(d)
        + B.md(d.get("intro", ""))
        + B.flash(ctx, "support")
        + B.post_form(ctx, "support", inner, d.get("button_label") or "Envoyer la demande")
    )


def on_support(site, request, ctx):
    from modules.website.services import robot, visitor

    v = visitor(request, required=("name",))
    if not (v["email"] or v["phone"]):
        raise RuleError("RG01", "Indiquez un email ou un téléphone pour qu'on vous réponde.", "email")
    title = (request.POST.get("title") or "").strip()[:200]
    desc = (request.POST.get("description") or "").strip()[:5000]
    if not title or not desc:
        raise RuleError("RG01", "Indiquez l'objet et la description.")
    who = f"{v['name']} · {v['email']} · {v['phone']}"
    t = create_ticket(
        actor=robot(site.entity_id, "helpdesk.submit"),
        entity_id=site.entity_id,
        title=title,
        description=f"{desc}\n\n— Demande reçue par le site {site.name}\n{who}",
    )
    return {"message": f"Merci, votre demande est enregistrée sous le numéro **{t.number}**."}


B.register(
    B.BlockType(
        "support_request",
        "Demande d'assistance",
        {"title": "text", "intro": "rich", "button_label": "text"},
        render,
        "Contact",
        addon="website_helpdesk",
        sample={"title": "Besoin d'aide ?"},
    )
)
B.register_action("support", on_support)
