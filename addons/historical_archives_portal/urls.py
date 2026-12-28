"""Back office of the portal (/apps/historical_archives_portal) and the public API /api/v1/portal/<entity>/…

The public API takes no ERP token: anonymous visitors read the catalogue; online readers send the header
`X-Portal-Token`. A portal closed by its entity (P40) answers 404 on every route. Requests are limited per IP
address (P45)."""

import functools
import json

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.http import HttpResponse, JsonResponse
from django.urls import path
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from omni.vertical import REGISTRY, VResource, _error

from . import services as s
from .models import FeaturedUnit, NewsItem, PortalAccount, PortalPage, PortalRequest, SearchLog
from .workflows import account_flow, request_flow

M = "historical_archives_portal"
BASE = ["id", "entity_id"]
R = []


def res(model, slug, label, group, fields, writable=(), **kw):
    kw.setdefault("filters", set())
    R.append(VResource(model=model, endpoint=f"{M}/{slug}", module=M, label=label, group=group,
                       fields=[*BASE, *fields], writable=list(writable), **kw))


DESK, EDIT = "Demandes en ligne", "Contenu du portail"
res(PortalAccount, "accounts", "Comptes lecteurs en ligne", DESK,
    ["email", "full_name", "phone", "category_id", "research_topic", "rules_accepted", "id_document", "reader_id",
     "last_login", "status", "status_reason"], ["full_name", "phone", "category_id", "research_topic",
                                                "id_document"],
    workflow=account_flow, filters={"status", "category_id", "email"})
res(PortalRequest, "requests", "Demandes en ligne", DESK,
    ["account_id", "kind", "unit_id", "wanted_on", "reason", "reproduction_type_id", "pages", "reading_request_id",
     "reproduction_id", "status", "status_reason"], [], workflow=request_flow,
    filters={"status", "kind", "account_id", "wanted_on"})
res(PortalPage, "pages", "Pages", EDIT, ["slug", "title", "body", "order", "published"],
    ["slug", "title", "body", "order", "published"], filters={"published"})
res(NewsItem, "news", "Actualités", EDIT, ["title", "body", "published_on", "published"],
    ["title", "body", "published_on", "published"], ordering="-published_on", filters={"published"})
res(FeaturedUnit, "featured", "Fonds mis en avant", EDIT, ["unit_id", "caption", "order"],
    ["unit_id", "caption", "order"])
res(SearchLog, "search-log", "Journal des recherches", EDIT, ["query", "filters", "results", "searched_at"], [],
    ordering="-searched_at", filters={"results"})


# ── Public API ────────────────────────────────────────────────────────────────────────────────


def _ip(request) -> str:
    fwd = request.META.get("HTTP_X_FORWARDED_FOR", "")
    return (fwd.split(",")[0].strip() if fwd else request.META.get("REMOTE_ADDR", "")) or "?"


def public(fn):
    """Open portal only; rate limit per IP and minute (P45); business errors as JSON."""
    @csrf_exempt
    @functools.wraps(fn)
    def view(request, entity_id: int, *args, **kw):
        from omni.core.models import Entity
        if not Entity.objects.filter(pk=entity_id).exists() or not s.enabled(entity_id):
            return JsonResponse({"message": "Not found"}, status=404)
        limit = int(s._p("portal.rate_limit", entity_id))
        key = f"hap:{entity_id}:{_ip(request)}:{timezone.now():%Y%m%d%H%M}"
        hits = cache.get_or_set(key, 0, 70)
        if hits >= limit:
            return JsonResponse({"message": "Too many requests, try again in a minute."}, status=429)
        cache.set(key, hits + 1, 70)
        try:
            return fn(request, entity_id, *args, **kw)
        except ValidationError as e:
            return _error(e)
    return view


def _json(data, status=200):
    return JsonResponse(data, status=status, json_dumps_params={"default": str, "ensure_ascii": False})


def _body(request) -> dict:
    try:
        return json.loads(request.body or b"{}")
    except ValueError:
        return {}


def _account(request, entity_id):
    return s.from_token(entity_id, request.headers.get("X-Portal-Token", ""))


@public
def home_view(request, entity_id):
    return _json(s.home(entity_id))


@public
def facets_view(request, entity_id):
    return _json(s.facets(entity_id))


@public
def search_view(request, entity_id):
    return _json(s.search(entity_id, request.GET))


@public
def unit_view(request, entity_id, pk):
    data = s.unit_detail(entity_id, pk)
    return _json(data) if data else _json({"message": "Not found"}, 404)


@public
def page_view(request, entity_id, slug):
    data = s.page(entity_id, slug)
    return _json(data) if data else _json({"message": "Not found"}, 404)


@public
def file_view(request, entity_id, pk):
    found = s.file_for(entity_id, pk)
    if found is None:
        return _json({"message": "Not found"}, 404)
    o, data = found
    resp = HttpResponse(data, content_type=o.mime_type or "application/octet-stream")
    mode = "attachment" if s._p("portal.allow_download", entity_id) and request.GET.get("download") else "inline"
    resp["Content-Disposition"] = f'{mode}; filename="{o.filename}"'
    resp["X-Content-Type-Options"] = "nosniff"
    return resp


@public
def register_view(request, entity_id):
    if request.method != "POST":
        return _json({"message": "Method not allowed"}, 405)
    acc = s.register(entity_id, _body(request))
    return _json({"id": acc.pk, "status": acc.status}, 201)


@public
def login_view(request, entity_id):
    if request.method != "POST":
        return _json({"message": "Method not allowed"}, 405)
    b = _body(request)
    acc = s.login(entity_id, b.get("email", ""), b.get("password", ""))
    return _json({"token": acc.token, "expires": acc.token_expires, "status": acc.status})


@public
def logout_view(request, entity_id):
    if acc := _account(request, entity_id):
        s.logout(acc)
    return _json({"ok": True})


@public
def me_view(request, entity_id):
    acc = _account(request, entity_id)
    if acc is None:
        return _json({"message": "Sign in again."}, 401)
    return _json(s.me(acc))


@public
def requests_view(request, entity_id):
    acc = _account(request, entity_id)
    if acc is None:
        return _json({"message": "Sign in again."}, 401)
    if request.method != "POST":
        return _json({"message": "Method not allowed"}, 405)
    r = s.submit(acc, _body(request))
    return _json({"id": r.pk, "status": r.status}, 201)


@public
def cancel_view(request, entity_id, pk):
    acc = _account(request, entity_id)
    if acc is None:
        return _json({"message": "Sign in again."}, 401)
    r = s.cancel(acc, pk)
    return _json({"id": r.pk, "status": r.status})


P = "portal/<int:entity_id>"
urlpatterns = [u for r in R for u in r.urls()] + [
    path(f"{P}/home", home_view),
    path(f"{P}/facets", facets_view),
    path(f"{P}/search", search_view),
    path(f"{P}/units/<int:pk>", unit_view),
    path(f"{P}/pages/<slug:slug>", page_view),
    path(f"{P}/files/<int:pk>", file_view),
    path(f"{P}/register", register_view),
    path(f"{P}/login", login_view),
    path(f"{P}/logout", logout_view),
    path(f"{P}/me", me_view),
    path(f"{P}/me/requests", requests_view),
    path(f"{P}/me/requests/<int:pk>/cancel", cancel_view),
]

from . import dashboard, i18n  # noqa: E402,F401

assert [r.endpoint for r in REGISTRY[M]] == [r.endpoint for r in R]

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("historical_archives_portal", "requests", "accounts")
