"""API and generic screens of module 143 (/apps/forms), plus the public endpoints:

* GET  /api/v1/forms/public/<slug>          the form as JSON (fields, conditions) for any front end;
* POST /api/v1/forms/public/<slug>/submit   JSON or form-encoded answer;
* GET  /api/v1/f/<slug>                     a standalone public page (escaped HTML, no script);
* POST /api/v1/f/<slug>                     the same page's answer.
"""

import json

from django.core.exceptions import ValidationError
from django.http import HttpResponse, JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.vertical import VResource, side_menu

from . import services as s
from .models import Form, FormCategory, FormField, Submission
from .workflows import form_flow, submission_flow

M = "forms"
R = []
BASE = ["id", "entity_id"]


def res(model, slug, label, group, fields, writable=(), **kw):
    kw.setdefault("filters", set())
    R.append(
        VResource(
            model=model,
            endpoint=f"{M}/{slug}",
            module=M,
            label=label,
            group=group,
            fields=[*BASE, *fields],
            writable=list(writable),
            **kw,
        )
    )


FORMS, ANSWERS, REFS = "Formulaires", "Réponses", "Référentiels"
FORM_W = [
    "code",
    "name",
    "category_id",
    "description",
    "slug",
    "submit_label",
    "success_message",
    "redirect_url",
    "notify_emails",
    "max_submissions",
    "close_at",
    "one_per_email",
    "ask_consent",
    "consent_text",
    "retention_days",
    "allowed_origins",
    "target",
    "target_ref",
]
res(
    Form,
    "forms",
    "Formulaires",
    FORMS,
    [*FORM_W, "submissions_count", "status", "published_at"],
    FORM_W,
    workflow=form_flow,
    filters={"code", "category_id", "target"},
    ordering="name",
    actions={"duplicate": s.duplicate, "summary": s.summary},
    action_perms=("change_form",),
)
FIELD_W = [
    "form_id",
    "order",
    "key",
    "label",
    "kind",
    "required",
    "placeholder",
    "help_text",
    "options",
    "default",
    "min_value",
    "max_value",
    "max_length",
    "pattern",
    "page",
    "width",
    "visible_if",
    "maps_to",
]
res(
    FormField,
    "fields",
    "Champs",
    FORMS,
    FIELD_W,
    FIELD_W,
    filters={"form_id", "kind"},
    ordering="order",
    validate=s.check_field,
)
res(
    Submission,
    "submissions",
    "Réponses",
    ANSWERS,
    [
        "number",
        "form_id",
        "data",
        "email",
        "source",
        "page_url",
        "origin",
        "consent",
        "contact_id",
        "assigned_to_id",
        "linked_ref",
        "anonymized_at",
        "status",
        "status_reason",
        "created_at",
    ],
    ["contact_id", "assigned_to_id"],
    workflow=submission_flow,
    filters={"form_id", "source", "email"},
)
res(
    FormCategory,
    "categories",
    "Catégories",
    REFS,
    ["code", "name", "order", "is_active"],
    ["code", "name", "order", "is_active"],
    ordering="order",
)


# ── Public endpoints ──────────────────────────────────────────────────────────────────────────

HEADERS = {
    "Content-Security-Policy": "default-src 'none'; img-src https: data:; style-src 'unsafe-inline'; "
    "form-action 'self'",
    "X-Content-Type-Options": "nosniff",
}


def _form(slug):
    return Form.objects.filter(slug=slug, archived_at__isnull=True).exclude(status="draft").first()


def _ip(request):
    return request.META.get("REMOTE_ADDR")


def _origin(request):
    return request.META.get("HTTP_ORIGIN") or request.META.get("HTTP_REFERER", "")


def errors_of(e: ValidationError) -> dict:
    return e.message_dict if hasattr(e, "error_dict") else {"__all__": e.messages}


def public_json(request, slug):
    form = _form(slug)
    if form is None:
        return JsonResponse({"message": "Not found"}, status=404)
    return JsonResponse(s.public_schema(form))


@csrf_exempt
def public_submit(request, slug):
    form = _form(slug)
    if form is None or request.method != "POST":
        return JsonResponse({"message": "Not found"}, status=404)
    if (request.content_type or "").startswith("application/json"):
        try:
            data = json.loads(request.body or "{}")
        except ValueError:
            return JsonResponse({"message": "Expected a JSON object"}, status=400)
    else:
        data = {
            k: (request.POST.getlist(k) if len(request.POST.getlist(k)) > 1 else v) for k, v in request.POST.items()
        }
    try:
        sub = s.submit(
            form=form,
            data=data,
            source=str(data.get("_source") or "web")[:20]
            if data.get("_source") in ("web", "website", "api")
            else "web",
            ip=_ip(request),
            origin=_origin(request),
            page_url=str(data.get("_page") or "")[:500],
        )
    except ValidationError as e:
        return JsonResponse({"message": "Invalid data", "errors": errors_of(e)}, status=422)
    return JsonResponse(
        {"ok": True, "number": sub.number, "message": form.success_message, "redirect": form.redirect_url}
    )


def _page(form, body):
    html = (
        f'<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" '
        f'content="width=device-width,initial-scale=1"><title>{s.escape(form.name)}</title><style>'
        f"body{{font-family:system-ui,sans-serif;max-width:680px;margin:40px auto;padding:0 16px;color:#0f172a}}"
        f"{s.FORM_CSS}</style></head><body><h1>{s.escape(form.name)}</h1>{body}</body></html>"
    )
    r = HttpResponse(html)
    for k, v in HEADERS.items():
        r[k] = v
    return r


@csrf_exempt
def public_page(request, slug):
    form = _form(slug)
    if form is None:
        return HttpResponse("<!DOCTYPE html><p>Formulaire introuvable.</p>", status=404)
    action = ""  # posts to the page's own address (also behind the web front's /f/<address> relay)
    if request.method == "POST":
        data = {
            k: (request.POST.getlist(k) if len(request.POST.getlist(k)) > 1 else v) for k, v in request.POST.items()
        }
        try:
            s.submit(form=form, data=data, ip=_ip(request), origin=_origin(request))
        except ValidationError as e:
            r = _page(form, s.render_html(form, action=action, errors=errors_of(e), values=data))
            r.status_code = 422
            return r
        return _page(form, s.render_html(form, action=action, message=form.success_message))
    return _page(form, s.render_html(form, action=action))


urlpatterns = [
    path("forms/public/<slug:slug>", public_json),
    path("forms/public/<slug:slug>/submit", public_submit),
    path("f/<slug:slug>", public_page),
] + [u for r in R for u in r.urls()]

from . import dashboard  # noqa: E402,F401

side_menu(M, "submissions", "forms", create="forms", counts={"submissions": "status=received"})
