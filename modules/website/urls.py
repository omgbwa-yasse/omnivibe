"""API and generic screens of module 130 (/apps/website), and the public sites:

GET  /api/v1/s/<site>/[<path>]            a page (live blocks; `?preview=<token>` shows the drafts)
GET  /api/v1/s/<site>/blog[/<post>]       the blog
GET  /api/v1/s/<site>/sitemap.xml | robots.txt
POST /api/v1/s/<site>/_do/<action>?next=  the POST handlers of the add-on blocks (form, cart, booking, order…)
GET  /api/v1/website/host/<domain>/...    the same, found by the site's own domain (used by the web front)
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import HttpResponse, HttpResponsePermanentRedirect, HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.urls import path, re_path
from django.views.decorators.csrf import csrf_exempt
from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError as BadRequest
from rest_framework.response import Response

from omni.core.permissions import accessible_entities, ensure_perm, has_perm
from omni.vertical import VResource, side_menu

from . import addons, render
from . import blocks as B
from . import services as s
from .models import (
    Component,
    MediaAsset,
    MenuItem,
    Page,
    PageRevision,
    PageView,
    Post,
    PostCategory,
    PostTag,
    Redirect,
    Site,
    Theme,
)
from .workflows import page_flow, post_flow, site_flow

M = "website"
R = []


def res(model, slug, label, group, fields, writable=(), **kw):
    kw.setdefault("filters", set())
    R.append(
        VResource(
            model=model,
            endpoint=f"{M}/{slug}",
            module=M,
            label=label,
            group=group,
            fields=["id", "entity_id", *fields],
            writable=list(writable),
            **kw,
        )
    )


SITE, CONTENT, BLOG, REFS = "Sites", "Contenu", "Blog", "Référentiels"
SITE_W = [
    "code",
    "name",
    "slug",
    "domain",
    "tagline",
    "logo_url",
    "favicon_url",
    "theme_id",
    "primary_color",
    "default_language",
    "languages",
    "footer_text",
    "social",
    "contact_email",
    "contact_phone",
    "address",
    "seo_title",
    "seo_description",
    "maintenance_message",
    "track_visits",
    "analytics_url",
    "analytics_site_id",
]
res(
    Site,
    "sites",
    "Sites",
    SITE,
    [*SITE_W, "home_page_id", "status", "status_reason", "published_at"],
    SITE_W,
    workflow=site_flow,
    validate=s.check_site,
    ordering="name",
    actions={
        "starter": s.create_starter,
        "preview_link": s.preview_link,
        "set_theme": s.set_theme,
        "blocks": s.block_library,
        "stats": s.stats,
    },
    action_perms=("change_site",),
)
PAGE_W = [
    "site_id",
    "parent_id",
    "title",
    "slug",
    "language",
    "translation_of_id",
    "template",
    "blocks",
    "seo_title",
    "seo_description",
    "og_image",
    "noindex",
    "in_menu",
    "order",
    "publish_at",
]
EDIT = {
    "add_block": s.add_block,
    "update_block": s.update_block,
    "move_block": s.move_block,
    "remove_block": s.remove_block,
    "duplicate_block": s.duplicate_block,
    "set_blocks": s.set_blocks,
    "undo": s.undo,
    "restore": s.restore,
    "outline": s.outline,
    "duplicate": s.duplicate_page,
    "translate": s.translate_page,
}
res(
    Page,
    "pages",
    "Pages",
    CONTENT,
    [*PAGE_W, "path", "version", "status", "published_at", "updated_at"],
    PAGE_W,
    workflow=page_flow,
    validate=s.validate_page,
    clean_exclude=("path",),  # path is computed by prepare_page (RG01), after full_clean
    filters={"site_id", "language", "path"},
    ordering="order",
    actions=EDIT,
    action_perms=("change_page",),
)
res(
    PageRevision,
    "revisions",
    "Révisions",
    CONTENT,
    ["page_id", "version", "title", "note", "by_ai", "created_at", "created_by_id"],
    [],
    filters={"page_id"},
)
res(
    MenuItem,
    "menu",
    "Menus",
    CONTENT,
    ["site_id", "location", "label", "page_id", "url", "parent_id", "order", "new_tab", "language"],
    ["site_id", "location", "label", "page_id", "url", "parent_id", "order", "new_tab", "language"],
    validate=s.check_menu,
    filters={"site_id", "location"},
    ordering="order",
)
res(
    MediaAsset,
    "media",
    "Médiathèque",
    CONTENT,
    ["site_id", "name", "url", "alt", "kind", "tags"],
    ["site_id", "name", "url", "alt", "kind", "tags"],
    validate=s.check_media,
    filters={"site_id", "kind"},
)
POST_W = [
    "site_id",
    "title",
    "slug",
    "excerpt",
    "cover_url",
    "blocks",
    "category_id",
    "tags",
    "author_name",
    "language",
]
res(
    Post,
    "posts",
    "Articles",
    BLOG,
    [*POST_W, "status", "published_at"],
    POST_W,
    workflow=post_flow,
    validate=s.check_post,
    clean_exclude=("slug",),  # slug derived from the title by check_post, after full_clean
    filters={"site_id", "category_id"},
)
res(
    PostCategory,
    "post-categories",
    "Catégories d'articles",
    BLOG,
    ["code", "name", "order", "is_active"],
    ["code", "name", "order", "is_active"],
    ordering="order",
)
res(
    Theme,
    "themes",
    "Thèmes",
    REFS,
    [
        "code",
        "name",
        "primary_color",
        "secondary_color",
        "background_color",
        "text_color",
        "font",
        "radius",
        "custom_css",
        "design",
        "order",
        "is_active",
    ],
    [
        "code",
        "name",
        "primary_color",
        "secondary_color",
        "background_color",
        "text_color",
        "font",
        "radius",
        "custom_css",
        "design",
        "order",
        "is_active",
    ],
    validate=s.check_theme,
    ordering="order",
)
res(
    Redirect,
    "redirects",
    "Redirections",
    SITE,
    ["site_id", "source", "target", "permanent", "hits"],
    ["site_id", "source", "target", "permanent"],
    validate=s.check_redirect,
    filters={"site_id"},
)
res(
    Component,
    "components",
    "Composants réutilisables",
    CONTENT,
    ["site_id", "code", "name", "description", "blocks"],
    ["site_id", "code", "name", "description", "blocks"],
    validate=s.check_component,
    filters={"site_id"},
)
res(
    PostTag,
    "post-tags",
    "Étiquettes d'articles",
    BLOG,
    ["code", "name", "order", "is_active"],
    ["code", "name", "order", "is_active"],
    ordering="order",
)
res(PageView, "views", "Visites", SITE, ["site_id", "path", "day", "views"], [], filters={"site_id", "day", "path"})


# ── Public sites ─────────────────────────────────────────────────────────────────────────────


def _html(body: str, status: int = 200, content_type: str = "text/html; charset=utf-8") -> HttpResponse:
    r = HttpResponse(body, status=status, content_type=content_type)
    r["Content-Security-Policy"] = render.csp()
    r["X-Content-Type-Options"] = "nosniff"
    r["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return r


def _ctx(request, site: Site, path: str, preview: bool) -> dict:
    base = request.headers.get("X-Omni-Site-Base")
    if base is None:
        base = f"/s/{site.slug}"
    lang = request.GET.get("lang") or site.default_language
    return {
        "site": site,
        "base": base.rstrip("/"),
        "path": "/" + path.strip("/"),
        "lang": lang[:5],
        "preview": preview,
        "outline": preview and request.GET.get("outline") == "1",
        "request": request,
        "entity_id": site.entity_id,
    }


def serve(request, site: Site, path: str = ""):
    path = path.strip("/")
    preview = s.read_preview(request.GET.get("preview", ""), site)
    ctx = _ctx(request, site, path, preview)
    if site.archived_at or (site.status != "online" and not preview):
        status = "Site en construction" if site.status == "draft" else "Maintenance"
        return _html(render.message_page(site, ctx, site.maintenance_message, status), 503)
    if path.startswith("_do/") and request.method == "POST":
        return _do(request, site, path.split("/", 1)[1], ctx)
    if path == "robots.txt":
        return _html(
            f"User-agent: *\nAllow: /\nSitemap: {request.build_absolute_uri(ctx['base'] + '/sitemap.xml')}\n",
            content_type="text/plain",
        )
    if path == "sitemap.xml":
        return _html(render.sitemap(site, request.build_absolute_uri(ctx["base"])), content_type="application/xml")
    if path == "blog/rss.xml":
        from .blocks_more import rss

        return _html(
            rss(site, request.build_absolute_uri(ctx["base"])), content_type="application/rss+xml; charset=utf-8"
        )
    if path == "blog":
        return _html(render.render_blog(site, ctx))
    if path.startswith("blog/"):
        post = Post.objects.filter(site=site, slug=path[5:], archived_at__isnull=True).first()
        if post and (post.status == "published" or preview):
            return _html(render.render_post(post, ctx))
    qs = Page.objects.filter(site=site, path=path, archived_at__isnull=True).select_related("site", "site__theme")
    page = qs.filter(language=ctx["lang"]).first() or qs.filter(language=site.default_language).first()
    if page and (page.status == "published" or preview):
        if not preview:
            s.count_view(site, "/" + path)
        return _html(render.render_page(page, ctx))
    if r := s.find_redirect(site, "/" + path):
        target = r.target if r.target.startswith(("http", "/s/")) else ctx["base"] + r.target
        return (HttpResponsePermanentRedirect if r.permanent else HttpResponseRedirect)(target)
    return _html(
        render.message_page(site, ctx, "Cette page n'existe pas ou n'est plus en ligne.", "Page introuvable"), 404
    )


def _target_page(site, ctx, request):
    nxt = (request.GET.get("next") or "/").strip("/")
    page = Page.objects.filter(site=site, path=nxt, archived_at__isnull=True).first()
    ctx["path"] = "/" + nxt
    return page


def _do(request, site, name, ctx):
    fn = B.ACTIONS.get(name)
    if fn is None or not addons.code_on(fn, site):
        return _html(render.message_page(site, ctx, "Action inconnue.", "Erreur"), 404)
    page = _target_page(site, ctx, request)
    if B.honeypot_filled(request):
        out = {"message": "Merci."}
    else:
        token = B.current_site.set(site)
        try:
            with transaction.atomic():
                out = fn(site, request, ctx) or {}
        except ValidationError as e:
            out = {"error": " ".join(e.messages), "errors": e.message_dict if hasattr(e, "error_dict") else {}}
        finally:
            B.current_site.reset(token)
    if out.get("redirect"):
        r = HttpResponseRedirect(out["redirect"])
        _cookies(r, out)
        return r
    if out.get("html"):
        return _html(render.document(site, title=out.get("title", site.name), body=out["html"], ctx=ctx))
    ctx["flash"] = out
    ctx.setdefault("action_state", {})[name] = out
    status = out.get("status") or (422 if out.get("error") else 200)
    if page is None:
        r = _html(
            render.message_page(site, ctx, out.get("message") or out.get("error", ""), out.get("title", "")), status
        )
    else:
        r = _html(render.render_page(page, ctx), status)
    _cookies(r, out)
    return r


def _cookies(response, out: dict) -> None:
    """Add-ons keep a visitor token (cart) in an httpOnly cookie: {"cookies": {name: value}}."""
    for name, value in (out.get("cookies") or {}).items():
        response.set_cookie(name, value, max_age=60 * 60 * 24 * 30, httponly=True, samesite="Lax")


@csrf_exempt
def by_slug(request, slug, path=""):
    site = Site.objects.filter(slug=slug).select_related("theme").first()
    if site is None:
        return _html("<!DOCTYPE html><p>Site introuvable.</p>", 404)
    return serve(request, site, path)


@csrf_exempt
def by_host(request, host, path=""):
    host = host.lower().removeprefix("www.")
    site = Site.objects.filter(domain__in=[host, f"www.{host}"]).select_related("theme").first()
    if site is None:
        return _html("<!DOCTYPE html><p>Site introuvable.</p>", 404)
    return serve(request, site, path)


def block_catalog(request):
    """GET website/blocks[?site=<id>] — the block library, for the editor and the AI; with `site`, only the blocks
    of the add-ons that are on for this site."""
    from django.http import JsonResponse

    from omni.api import _auth

    if denied := _auth(request):
        return denied
    library = B.catalog()
    if ref := request.GET.get("site"):
        site = _sites(request).filter(pk=int(ref) if ref.isdecimal() else 0).first()
        if site is None or not has_perm(request.user, f"{M}.view_site", entity_id=site.entity_id):
            return JsonResponse({"message": "Not found"}, status=404)
        library = addons.catalog(site)
    return JsonResponse(
        {"blocks": library, "style": {k: (list(v) if isinstance(v, tuple) else v) for k, v in B.STYLE.items()}}
    )


def _sites(request):
    return Site.objects.filter(entity__in=accessible_entities(request.user), archived_at__isnull=True)


@api_view(["GET", "POST"])
def site_addons(request, pk: int):
    """Add-ons of one site. POST {"addon": name, "enabled": bool} switches one on or off."""
    site = get_object_or_404(_sites(request), pk=pk)
    ensure_perm(request.user, f"{M}.view_site", entity_id=site.entity_id)
    if request.method == "POST":
        name, enabled = request.data.get("addon"), request.data.get("enabled")
        if not isinstance(name, str) or not isinstance(enabled, bool):
            raise BadRequest({"addon": ["Expected {addon: name, enabled: true or false}."]})
        site = addons.set_addon(site, name, enabled, actor=request.user)
    return Response(
        {
            "site": {"id": site.pk, "name": site.name, "slug": site.slug, "entity_id": site.entity_id},
            "can_manage": has_perm(request.user, f"{M}.change_site", entity_id=site.entity_id),
            "addons": addons.describe(site),
        }
    )


urlpatterns = [
    path("website/blocks", block_catalog),
    # Before the resources: `<pk>/<action>` would take « addons » for a transition.
    path("website/sites/<int:pk>/addons", site_addons),
    path("s/<slug:slug>", by_slug),
    path("s/<slug:slug>/", by_slug),
    re_path(r"^s/(?P<slug>[\w-]+)/(?P<path>.+)$", by_slug),
    path("website/host/<str:host>/", by_host),
    re_path(r"^website/host/(?P<host>[^/]+)/(?P<path>.+)$", by_host),
] + [u for r in R for u in r.urls()]

from . import dashboard  # noqa: E402,F401

side_menu(M, "pages", "sites", "posts", create="pages")
