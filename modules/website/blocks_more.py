"""More blocks of module 130, after the « cadres » of a library portal: HTML code (filtered), breadcrumb, menu,
site search, RSS feed, one article, portfolio. The site's statistics pixel (Matomo / Piwik) is in render.py.

Every block renders on the server: no script reaches the visitor (the CSP of the site forbids them anyway)."""

from __future__ import annotations

from html import escape
from html.parser import HTMLParser

from django.db.models import Q

from . import blocks as B

# ── HTML code ─────────────────────────────────────────────────────────────────────────────────

ALLOWED = {
    "p", "br", "hr", "h2", "h3", "h4", "strong", "b", "em", "i", "u", "s", "small", "sup", "sub", "blockquote",
    "ul", "ol", "li", "dl", "dt", "dd", "a", "img", "figure", "figcaption", "table", "thead", "tbody", "tr", "th",
    "td", "caption", "div", "span", "section", "article", "code", "pre", "mark", "abbr", "iframe",
}  # fmt: skip
VOID = {"br", "hr", "img"}
ATTRS = {"href", "src", "alt", "title", "class", "width", "height", "colspan", "rowspan", "target", "rel", "style"}
IFRAME_HOSTS = ("https://www.youtube-nocookie.com/", "https://player.vimeo.com/", "https://www.openstreetmap.org/")
DROP_CONTENT = {"script", "style", "template", "noscript", "object", "embed", "form", "input", "button", "textarea"}


class _Clean(HTMLParser):
    """Allow-list filter: unknown tags are dropped (their text kept), script-like tags with their content, every
    on* attribute, javascript: links, style with url()/expression(), iframes outside the video and map hosts."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.skip = 0
        self.open: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in DROP_CONTENT:
            self.skip += 1
            return
        if self.skip or tag not in ALLOWED:
            return
        kept = []
        for k, v in attrs:
            v = v or ""
            if k not in ATTRS:
                continue
            if k in ("href", "src") and not B.safe_url(v):
                continue
            if k == "style" and any(x in v.lower() for x in ("url(", "expression", "javascript", "@import")):
                continue
            kept.append(f' {k}="{escape(v)}"')
        if tag == "iframe" and not any(v.startswith(IFRAME_HOSTS) for k, v in attrs if k == "src" and v):
            return
        if tag == "a" and any(k == "target" for k, _ in attrs):
            kept.append(' rel="noopener"')
        self.out.append(f"<{tag}{''.join(kept)}>")
        if tag not in VOID:
            self.open.append(tag)

    def handle_endtag(self, tag):
        if tag in DROP_CONTENT:
            self.skip = max(0, self.skip - 1)
            return
        if self.skip or tag not in self.open:
            return
        while self.open:
            t = self.open.pop()
            self.out.append(f"</{t}>")
            if t == tag:
                break

    def handle_data(self, data):
        if not self.skip:
            self.out.append(escape(data))


def clean_html(raw: str) -> str:
    p = _Clean()
    p.feed(raw or "")
    p.close()
    return "".join(p.out) + "".join(f"</{t}>" for t in reversed(p.open))


def _html(d, ctx):
    return B.heading(d) + f'<div class="html-block">{clean_html(d.get("html", ""))}</div>'


# ── Breadcrumb, menu ───────────────────────────────────────────────────────────────────────────


def _breadcrumb(d, ctx):
    from .models import Page

    site, path = ctx["site"], ctx["path"].strip("/")
    crumbs = [(f"{ctx['base']}/", d.get("home_label") or "Accueil")]
    parts = [x for x in path.split("/") if x]
    for i in range(len(parts)):
        sub = "/".join(parts[: i + 1])
        page = Page.objects.filter(site=site, path=sub, status="published", archived_at__isnull=True).first()
        label = (page.live_title or page.title) if page else parts[i].replace("-", " ").capitalize()
        crumbs.append((f"{ctx['base']}/{sub}", label))
    items = [
        f'<li><a href="{escape(h)}">{escape(lbl)}</a></li>' if i < len(crumbs) - 1 else f"<li>{escape(lbl)}</li>"
        for i, (h, lbl) in enumerate(crumbs)
    ]
    return f'<nav class="crumbs" aria-label="Fil d\'Ariane"><ol>{"".join(items)}</ol></nav>'


def _menu_block(d, ctx):
    from .render import _menu

    return (
        B.heading(d)
        + f'<nav class="menu-block">{_menu(ctx["site"], ctx["lang"], d.get("location") or "header", ctx)}</nav>'
    )


# ── Search, RSS, one article ───────────────────────────────────────────────────────────────────


def _search(d, ctx):
    from .models import Page, Post

    q = (ctx["request"].GET.get("q") or "").strip()[:100]
    form = (
        f'<form class="shop-search" method="get" action="{ctx["base"]}{escape(ctx["path"])}">'
        f'<input type="search" name="q" value="{escape(q)}" '
        f'placeholder="{escape(d.get("placeholder") or "Rechercher sur le site")}" '
        'aria-label="Rechercher"><button class="btn" type="submit">Rechercher</button></form>'
    )
    if len(q) < 2:
        return B.heading(d) + form
    site = ctx["site"]
    hits = []
    for p in Page.objects.filter(site=site, status="published", archived_at__isnull=True, noindex=False).filter(
        Q(live_title__icontains=q)
        | Q(title__icontains=q)
        | Q(seo_description__icontains=q)
        | Q(live_blocks__icontains=q)
    )[:20]:
        hits.append((f"{ctx['base']}/{p.path}", p.live_title or p.title, p.seo_description))
    for p in Post.objects.filter(site=site, status="published", archived_at__isnull=True).filter(
        Q(title__icontains=q) | Q(excerpt__icontains=q) | Q(blocks__icontains=q) | Q(tags__icontains=q)
    )[:20]:
        hits.append((f"{ctx['base']}/blog/{p.slug}", p.title, p.excerpt))
    found = "".join(
        f'<li><a href="{escape(h)}"><strong>{escape(t)}</strong></a><br><small>{escape(x or "")}</small></li>'
        for h, t, x in hits
    )
    return (
        B.heading(d)
        + form
        + (
            f'<ul class="search-hits">{found}</ul>'
            if hits
            else f'<p class="muted">Aucun résultat pour « {escape(q)} ».</p>'
        )
    )


def rss(site, base_url: str) -> str:
    """RSS 2.0 feed of the blog (/blog/rss.xml)."""
    from django.utils.feedgenerator import Rss201rev2Feed

    from .models import Post

    feed = Rss201rev2Feed(
        title=site.name,
        link=base_url + "/blog",
        description=site.seo_description or site.tagline or site.name,
        language=site.default_language,
    )
    for p in Post.objects.filter(site=site, status="published", archived_at__isnull=True)[:30]:
        feed.add_item(
            title=p.title,
            link=f"{base_url}/blog/{p.slug}",
            description=p.excerpt,
            pubdate=p.published_at,
            categories=p.tags or [],
            unique_id=f"{base_url}/blog/{p.slug}",
        )
    return feed.writeString("utf-8")


def _rss(d, ctx):
    url = f"{ctx['base']}/blog/rss.xml"
    return (
        B.heading(d)
        + B.md(d.get("text") or "Suivez nos nouveautés dans votre lecteur de flux.")
        + f'<p><a class="btn" href="{escape(url)}">{B.icon("rss")} Flux RSS du blog</a></p>'
    )


def _article(d, ctx):
    from .models import Post

    p = Post.objects.filter(site=ctx["site"], slug=d.get("slug") or "", status="published").first()
    if p is None:
        return '<p class="muted">Article introuvable ou non publié.</p>'
    from .render import render_blocks

    body = (
        render_blocks(p.blocks or [], {**ctx, "_in_component": True})
        if d.get("full")
        else f"<p>{escape(p.excerpt)}</p>"
    )
    return (
        f'<article class="card">{B.img(p.cover_url, p.title)}<h2>{escape(p.title)}</h2>{body}'
        f'<p><a href="{ctx["base"]}/blog/{escape(p.slug)}">Lire la suite {B.icon("arrow-right", 16)}</a></p></article>'
    )


# ── Portfolio ──────────────────────────────────────────────────────────────────────────────────


def _portfolio(d, ctx):
    """Pictures of the media library, filtered by tag (chips): realisations, products, events…"""
    from .models import MediaAsset

    qs = MediaAsset.objects.filter(
        Q(site=ctx["site"]) | Q(site__isnull=True),
        entity_id=ctx["site"].entity_id,
        kind="image",
        archived_at__isnull=True,
    )
    if d.get("tag"):
        qs = qs.filter(tags__icontains=f'"{d["tag"]}"')
    items = list(qs.order_by("-id")[:60])
    if not items:
        return B.heading(d) + '<p class="muted">Ajoutez des images dans la médiathèque.</p>'
    tags = sorted({t for m in items for t in (m.tags or [])})
    cur = ctx["request"].GET.get("tag", "")
    base = f"{ctx['base']}{escape(ctx['path'])}"
    chips = "".join(
        f'<a class="chip{" on" if t == cur else ""}" href="{base}?tag={escape(t)}">{escape(t)}</a>' for t in tags
    )
    if cur:
        items = [m for m in items if cur in (m.tags or [])]
    cells = "".join(
        f'<figure class="pf">{B.img(m.url, m.alt or m.name)}<figcaption>{escape(m.name)}</figcaption></figure>'
        for m in items
    )
    return (
        B.heading(d)
        + (
            f'<div class="chips"><a class="chip{" on" if not cur else ""}" href="{base}">Tout</a>{chips}</div>'
            if tags
            else ""
        )
        + f'<div class="grid g{min(int(d.get("columns") or 3), 4)}">{cells}</div>'
    )


for bt in [
    B.BlockType("html", "Code HTML", {"title": "text", "html": "rich"}, _html, "Avancé",
                description="HTML libre, filtré : pas de script, pas d'attribut on*, iframes YouTube, Vimeo, OSM."),
    B.BlockType("breadcrumb", "Fil d'Ariane", {"home_label": "text"}, _breadcrumb, "Navigation"),
    B.BlockType("menu", "Menu", {"title": "text", "location": ("header", "footer")}, _menu_block, "Navigation"),
    B.BlockType("search", "Recherche sur le site", {"title": "text", "placeholder": "text"}, _search, "Navigation",
                sample={"title": "Rechercher"}),
    B.BlockType("rss", "Flux RSS", {"title": "text", "text": "rich"}, _rss, "Blog"),
    B.BlockType("article", "Article (un seul)", {"slug": "text", "full": "bool"}, _article, "Blog"),
    B.BlockType("portfolio", "Portfolio", {"title": "text", "tag": "text", "columns": "int"}, _portfolio, "Médias",
                sample={"title": "Nos réalisations"}),
]:  # fmt: skip
    B.register(bt)
