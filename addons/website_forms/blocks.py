"""Block « form » of the page builder: shows a published form of module 143; answers go to forms.submit
(source website, page address kept). The form is chosen by its public address (slug) or its code."""

from django.core.exceptions import ValidationError

from modules.forms import services as fs
from modules.forms.models import Form
from modules.website import blocks as B


def _find(site, ref):
    qs = Form.objects.filter(entity_id=site.entity_id, archived_at__isnull=True)
    return qs.filter(slug=ref).first() or qs.filter(code=ref).first()


def render(d, ctx):
    form = _find(ctx["site"], d.get("form"))
    if form is None:
        return '<p class="muted">Formulaire : indiquez le code d\'un formulaire publié (module Formulaires).</p>'
    state = (ctx.get("action_state") or {}).get("form") or {}
    mine = state.get("form") == form.slug
    action = f"{ctx['base']}/_do/form?next={B.quote(ctx['path'])}&form={form.slug}"
    return (
        B.heading(d)
        + B.md(d.get("intro", ""))
        + fs.render_html(
            form,
            action=action,
            errors=state.get("errors") if mine else None,
            values=state.get("values") if mine else None,
            message=state.get("message", "") if mine else "",
        )
    )


def submit(site, request, ctx):
    form = _find(site, request.GET.get("form", ""))
    if form is None:
        return {"error": "Formulaire introuvable."}
    data = {k: (request.POST.getlist(k) if len(request.POST.getlist(k)) > 1 else v) for k, v in request.POST.items()}
    try:
        fs.submit(
            form=form,
            data=data,
            source="website",
            ip=request.META.get("REMOTE_ADDR"),
            origin=request.META.get("HTTP_ORIGIN") or request.META.get("HTTP_REFERER", ""),
            page_url=ctx["path"],
        )
    except ValidationError as e:
        errors = e.message_dict if hasattr(e, "error_dict") else {"__all__": e.messages}
        return {"form": form.slug, "errors": errors, "values": data, "error": "", "status": 422}
    if form.redirect_url:
        return {"redirect": form.redirect_url}
    return {"form": form.slug, "message": form.success_message}


B.register(
    B.BlockType(
        "form",
        "Formulaire",
        {"title": "text", "intro": "rich", "form": "text"},
        render,
        "Contact",
        addon="website_forms",
        sample={"title": "Écrivez-nous", "form": "contact"},
        description="form = code ou adresse publique d'un formulaire publié (module Formulaires)",
    )
)
B.register_action("form", submit)
