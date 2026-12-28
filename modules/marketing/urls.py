"""API and generic screens of module 24 (/apps/marketing), the public tracking links (open pixel, click redirect,
one-click unsubscribe) and the content calendar."""

import base64
import datetime as dt
import functools
import html

from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
from django.urls import path
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from omni.core.permissions import accessible_entities, ensure_perm, has_perm
from omni.vertical import REGISTRY, VResource

from . import services as s
from .models import (
    Campaign,
    CampaignCost,
    CampaignRecipient,
    ContentItem,
    MailingList,
    MessageTemplate,
    Segment,
    Subscription,
    Suppression,
    TrackedLink,
)
from .workflows import campaign_flow, content_flow

M = "marketing"
BASE = ["id", "entity_id"]
REF = ["code", "name", "order", "is_active"]
R = []


def guard(perm: str, fn):
    @functools.wraps(fn)
    def run(obj, actor, data):
        ensure_perm(actor, f"{M}.{perm}", entity_id=obj.entity_id)
        return fn(obj, actor, data)

    return run


def res(model, slug, label, group, fields, writable=(), **kw):
    R.append(VResource(model=model, endpoint=f"{M}/{slug}", module=M, label=label, group=group,
                       fields=[*BASE, *fields], writable=list(writable), **kw))


CAMP, AUD, CONT, REFS = "Campagnes", "Audiences", "Calendrier de contenu", "Modèles"

res(Campaign, "campaigns", "Campagnes", CAMP,
    ["number", "name", "code", "objective", "channel", "segment_id", "mailing_list_id", "template_id", "subject",
     "body", "sender_name", "reply_to", "ab_test", "subject_b", "body_b", "ab_split", "ab_winner", "scheduled_at",
     "budget", "owner_id", "approved_by_id", "approved_at", "sent_at", "recipients_count", "sent_count",
     "failed_count", "opened_count", "clicked_count", "unsubscribed_count", "leads_count", "revenue", "cost",
     "status", "status_reason"],
    ["name", "code", "objective", "channel", "segment_id", "mailing_list_id", "template_id", "subject", "body",
     "sender_name", "reply_to", "ab_test", "subject_b", "body_b", "ab_split", "scheduled_at", "budget", "owner_id"],
    workflow=campaign_flow, validate=s.validate_campaign, ordering="-created_at",
    numbering={"setting": "numbering.campaign_pattern", "name": "campaign"},
    filters={"status", "channel", "objective", "owner_id", "segment_id", "mailing_list_id", "code", "number"},
    actions={"preview_audience": guard("view_campaign", s.preview_audience),
             "stats": guard("view_campaign", s.stats),
             "pick_winner": guard("change_campaign", s.pick_winner),
             "duplicate": guard("add_campaign", s.duplicate)},
    icon="megaphone", short="Campagnes")
res(CampaignRecipient, "recipients", "Destinataires", CAMP,
    ["campaign_id", "contact_id", "lead_id", "name", "address", "variant", "state", "error", "sent_at", "opened_at",
     "open_count", "clicked_at", "click_count", "unsubscribed_at", "created_lead_id"], [],
    filters={"campaign_id", "state", "variant", "address"},
    actions={"mark_bounced": guard("change_campaign", s.mark_bounced)})
res(TrackedLink, "links", "Liens suivis", CAMP, ["campaign_id", "url", "clicks"], [], ordering="-clicks",
    filters={"campaign_id"})
res(CampaignCost, "costs", "Coûts des campagnes", CAMP, ["campaign_id", "label", "on", "amount", "supplier_id"],
    ["campaign_id", "label", "on", "amount", "supplier_id"], ordering="-on", filters={"campaign_id", "on"})

res(MailingList, "lists", "Listes de diffusion", AUD, [*REF, "description", "is_public"],
    [*REF, "description", "is_public"], filters={"is_active"})
res(Subscription, "subscriptions", "Abonnés", AUD,
    ["mailing_list_id", "contact_id", "lead_id", "email", "phone", "name", "source", "consent_at", "unsubscribed_at",
     "status"],
    ["mailing_list_id", "contact_id", "lead_id", "email", "phone", "name", "source"],
    validate=s.validate_subscription, ordering="-created_at",
    filters={"mailing_list_id", "status", "email", "contact_id", "source"},
    actions={"suppress": guard("change_subscription", s.add_suppression)}, icon="users")
res(Segment, "segments", "Segments", AUD, [*REF, "base", "rules", "last_count"], [*REF, "base", "rules"],
    validate=s.validate_segment, filters={"is_active", "base"},
    actions={"count": guard("view_segment", s.count_segment)})
res(Suppression, "suppressions", "Liste d'exclusion", AUD, ["email", "phone", "reason", "note", "created_at"],
    ["email", "phone", "reason", "note"], ordering="-created_at", filters={"reason", "email", "phone"})

res(ContentItem, "contents", "Publications", CONT,
    ["title", "channel", "campaign_id", "publish_on", "publish_time", "body", "asset_url", "hashtags", "author_id",
     "reviewer_id", "approved_at", "published_url", "reach", "engagements", "status", "status_reason"],
    ["title", "channel", "campaign_id", "publish_on", "publish_time", "body", "asset_url", "hashtags", "author_id"],
    workflow=content_flow, validate=s.validate_content, ordering="publish_on",
    filters={"status", "channel", "campaign_id", "publish_on", "author_id"},
    actions={"record_results": guard("change_contentitem", s.record_results)}, icon="calendar-days",
    short="Publications")

res(MessageTemplate, "templates", "Modèles de message", REFS, [*REF, "channel", "subject", "body"],
    [*REF, "channel", "subject", "body"], filters={"is_active", "channel"},
    actions={"preview": guard("view_messagetemplate", s.template_preview)})


# ── Public tracking (no account) ──────────────────────────────────────────────────────────────

PIXEL = base64.b64decode("R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7")


def open_view(request, token: str):
    s.track_open(token)
    response = HttpResponse(PIXEL, content_type="image/gif")
    response["Cache-Control"] = "no-store"
    return response


def click_view(request, token: str, link_id: int):
    url = s.track_click(token, link_id)
    if not url:
        return HttpResponse(status=404)
    return HttpResponseRedirect(url)


def unsubscribe_view(request, token: str):
    """One-click unsubscribe (RFC 8058 POST, or a link in the message): no question asked."""
    everything = request.GET.get("all") == "1" or request.POST.get("all") == "1"
    try:
        out = s.unsubscribe(token=token, everything=everything)
    except Exception:                                              # noqa: BLE001 — unknown token
        return HttpResponse("Lien inconnu ou expiré.", status=404, content_type="text/plain; charset=utf-8")
    if request.headers.get("Accept", "").startswith("application/json"):
        return JsonResponse(out)
    again = "" if everything else (f'<p><a href="?all=1">{html.escape("Ne plus rien recevoir de notre part")}</a>'
                                   "</p>")
    page = ("<!doctype html><meta charset='utf-8'><title>Désinscription</title>"
            "<body style='font-family:sans-serif;max-width:32rem;margin:4rem auto'>"
            "<h1>Vous êtes désinscrit(e).</h1><p>Vous ne recevrez plus ces messages.</p>" + again + "</body>")
    return HttpResponse(page)


def calendar_view(request):
    """F12 — Content calendar: contents and campaigns of a period (?start=YYYY-MM-DD&days=42)."""
    from omni.api import _auth

    if denied := _auth(request):
        return denied
    ids = list(accessible_entities(request.user).values_list("id", flat=True))
    try:
        eid = int(request.GET.get("entity") or 0)
    except ValueError:
        eid = 0
    eid = eid if eid in ids else (ids[0] if ids else 0)
    if not eid or not has_perm(request.user, f"{M}.view_contentitem", entity_id=eid):
        return JsonResponse({"message": "Forbidden"}, status=403)
    try:
        start = dt.date.fromisoformat(request.GET.get("start") or "")
    except ValueError:
        start = timezone.localdate().replace(day=1)
    days = max(1, min(93, int(request.GET.get("days") or 42)))
    return JsonResponse({"start": start.isoformat(), "days": days, "items": s.calendar(eid, start, days),
                         "can_edit": has_perm(request.user, f"{M}.add_contentitem", entity_id=eid)},
                        json_dumps_params={"default": str})


urlpatterns = [
    path(f"{M}/t/o/<str:token>.gif", open_view),
    path(f"{M}/t/c/<str:token>/<int:link_id>", click_view),
    path(f"{M}/u/<str:token>", csrf_exempt(unsubscribe_view)),
    path(f"{M}/calendar", calendar_view),
    *[u for r in R for u in r.urls()],
]

from . import dashboard  # noqa: E402,F401

assert [r.endpoint for r in REGISTRY[M]] == [r.endpoint for r in R]

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("marketing", "campaigns", "contents", "subscriptions")
