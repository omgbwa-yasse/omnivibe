"""Public rendering of the sites: a complete HTML document per page, no script, strict CSP (RG02, RG04)."""

from __future__ import annotations

from django.utils.html import escape

from . import blocks as B
from . import blocks_more  # noqa: F401 — registers the extra blocks
from .addons import block_on
from .design import DESIGN_CSS, font_vars, token_css
from .models import MenuItem, Page, Post, Site

PAD = {"none": "0", "sm": "24px", "md": "48px", "lg": "80px", "xl": "120px"}

BASE_CSS = """*{box-sizing:border-box}html,body{overflow-x:clip}
body{margin:0;font-family:var(--font);color:var(--text);background:var(--bg);
line-height:1.6}a{color:var(--primary)}img{max-width:100%;height:auto;border-radius:var(--radius)}
.wrap{max-width:1120px;margin:0 auto;padding:0 20px}.wide .wrap{max-width:1400px}.full .wrap{max-width:none;padding:0}
header.site{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--line)}
header.site .wrap{display:flex;align-items:center;justify-content:space-between;gap:16px;min-height:64px;flex-wrap:wrap}
.brand{display:flex;align-items:center;gap:10px;font-weight:700;font-size:1.15rem;color:var(--secondary);text-decoration:none}

.brand img{height:40px;border-radius:0}
nav.menu ul{display:flex;gap:18px;list-style:none;margin:0;padding:0;flex-wrap:wrap}
nav.menu a{color:var(--secondary);text-decoration:none;font-weight:500}nav.menu a.active{color:var(--primary)}
section.block{padding:var(--pad,48px) 0}.align-center{text-align:center}.align-right{text-align:right}
.hero{padding:72px 0;text-align:center}.hero h1{font-size:clamp(2rem,5vw,3.4rem);margin:0 0 12px;color:var(--secondary)}
.hero-img{color:#fff;background-size:cover;background-position:center;padding:120px 24px;border-radius:var(--radius)}
.hero-img h1{color:#fff}.lead{font-size:1.2rem;opacity:.85}
.actions{display:flex;gap:12px;justify-content:center;flex-wrap:wrap;margin-top:20px}
.btn{display:inline-block;padding:12px 22px;border-radius:var(--radius);background:var(--primary);color:#fff;
text-decoration:none;
font-weight:600}.btn-ghost{background:transparent;border:2px solid currentColor;color:inherit}.link{font-weight:600}
.grid{display:grid;gap:24px}.g1{grid-template-columns:1fr}.g2{grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr))}
.g3{grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr))}
.g4{grid-template-columns:repeat(auto-fit,minmax(min(100%,180px),1fr))}
.card{padding:24px;border:1px solid var(--line);border-radius:var(--radius);background:var(--surface)}
.icon{font-size:2rem}
.cta{padding:48px;border-radius:var(--radius);background:var(--primary);color:#fff;text-align:center}
.cta .btn{background:#fff;color:var(--primary)}
details{border-bottom:1px solid var(--line);padding:12px 0}summary{cursor:pointer;font-weight:600}
.price.highlight{border:2px solid var(--primary)}.amount{font-size:2rem;font-weight:700;color:var(--secondary)}
.stats strong{display:block;font-size:2.2rem;color:var(--primary)}
.avatar{width:56px;height:56px;object-fit:cover;border-radius:50%}
.person{text-align:center}.person .avatar{width:120px;height:120px}
.logos{display:flex;flex-wrap:wrap;gap:32px;align-items:center;justify-content:center}
.logos img{height:48px;filter:grayscale(1);opacity:.7}
blockquote.big{font-size:1.4rem;border-left:4px solid var(--primary);margin:0;padding-left:20px}
.video{position:relative;padding-top:56.25%}
.video iframe{position:absolute;inset:0;width:100%;height:100%;border:0;border-radius:var(--radius)}
.map iframe{width:100%;border:0;border-radius:var(--radius)}.contact{list-style:none;padding:0}
.muted{color:#64748b;font-style:italic}
footer.site{margin-top:48px;padding:32px 0;background:var(--foot);color:#e2e8f0}footer.site a{color:#fff}
footer.site .wrap{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap}
footer.site ul{list-style:none;display:flex;gap:14px;padding:0;margin:0}
.preview-bar{position:sticky;top:0;z-index:9;background:#f59e0b;color:#111;text-align:center;font-size:.85rem;padding:4px}

.omni-edit-outline section.block{outline:1px dashed transparent}
.omni-edit-outline section.block:hover{outline-color:var(--primary)}
.block-tag{display:none}
.omni-edit-outline .block-tag{display:inline-block;position:absolute;margin-top:-22px;font-size:11px;
background:var(--primary);color:#fff;padding:1px 6px;border-radius:4px}

article.post{max-width:760px;margin:0 auto}"""


FORM_CSS = """.omni-form{display:flex;flex-wrap:wrap;gap:12px;max-width:680px}
.omni-field{display:flex;flex-direction:column;
gap:4px;flex:1 1 100%}.omni-half{flex:1 1 calc(50% - 12px)}
.omni-form input,.omni-form select,.omni-form textarea{padding:10px;
border:1px solid #cbd5e1;border-radius:var(--radius);font:inherit;background:var(--surface);color:#0f172a}
.omni-form button{padding:12px 20px;
border:0;border-radius:var(--radius);background:var(--primary);color:#fff;font-weight:600;cursor:pointer}
.omni-err{color:#b91c1c}
.omni-form-done{padding:16px;border-radius:var(--radius);background:#ecfdf5;color:#065f46}
.omni-consent{flex:1 1 100%;font-size:.9em}
.omni-opt{display:block}table.omni{width:100%;border-collapse:collapse}
table.omni td,table.omni th{padding:8px;border-bottom:1px solid var(--line);text-align:left}
table.omni td.num{text-align:right;white-space:nowrap}details>summary.btn{list-style:none;cursor:pointer}
@media (max-width:640px){section.block{padding:min(var(--pad,48px),28px) 0}
nav.menu{min-width:0;max-width:100%}
nav.menu ul{flex-wrap:nowrap;overflow-x:auto;gap:14px;padding-bottom:4px}nav.menu a{white-space:nowrap}}
.seats{display:flex;flex-wrap:wrap;gap:6px;border:0;padding:0}.seat{border:1px solid #cbd5e1;
border-radius:var(--radius);padding:4px 8px}
.carousel{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;scroll-behavior:smooth;
border-radius:var(--radius)}.slide{position:relative;flex:0 0 100%;min-height:var(--h,420px);scroll-snap-align:start;
display:flex;align-items:center;justify-content:center;background:var(--secondary) center/cover;color:#fff}
.slide-text{max-width:640px;padding:24px;text-align:center;background:rgba(0,0,0,.35);border-radius:var(--radius)}
.slide-text h2{color:#fff;margin:0 0 8px}
.slide .nav{position:absolute;top:50%;transform:translateY(-50%);font-size:2.4rem;
color:#fff;text-decoration:none;padding:0 14px}.slide .prev{left:4px}.slide .next{right:4px}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px}.chip{padding:6px 12px;border:1px solid #cbd5e1;
border-radius:999px;text-decoration:none;color:var(--text)}.chip.on{background:var(--primary);color:#fff;border-color:var(--primary)}
.shop-search{display:flex;gap:8px;max-width:560px}.shop-search input{flex:1;min-height:44px;padding:10px 12px;
border:1px solid var(--line);background:var(--surface);color:var(--text);font:inherit;
border-radius:var(--radius)}.product-row{display:flex;gap:20px;overflow-x:auto;scroll-snap-type:x mandatory}
.product-row .card{flex:0 0 260px;scroll-snap-align:start}
.crumbs ol{display:flex;flex-wrap:wrap;gap:6px;list-style:none;padding:0;margin:0;font-size:.9rem}
.crumbs li+li:before{content:"/";margin-right:6px;color:#94a3b8}.search-hits{list-style:none;padding:0}
.search-hits li{padding:10px 0;border-bottom:1px solid var(--line)}
.pf{margin:0}.pf img{width:100%;aspect-ratio:4/3;object-fit:cover;
border-radius:var(--radius)}.pf figcaption{font-size:.9rem;padding-top:4px}.menu-block ul{list-style:none;padding:0}
.ico{display:inline-block;vertical-align:-.2em;flex-shrink:0}.icon{color:var(--primary)}
.icon .ico{width:36px;height:36px}.contact li{display:flex;gap:8px;align-items:center;margin:6px 0}
:focus-visible{outline:3px solid var(--primary);outline-offset:2px;transition:none}
h1,h2,h3{overflow-wrap:break-word;min-width:0}
@media (prefers-reduced-motion:reduce){*{scroll-behavior:auto!important;animation:none!important;
transition:none!important}}
.tags{display:flex;flex-wrap:wrap;gap:8px}.tag{text-decoration:none;color:var(--primary)}.cat-list{list-style:none;padding:0}
.cal{width:100%;border-collapse:collapse;table-layout:fixed}.cal th,.cal td{
border:1px solid var(--line);vertical-align:top;
padding:4px;height:86px;font-size:.85rem}
.cal td.off{background:var(--line);opacity:.6}.cal .ev{display:block;margin-top:2px;
padding:2px 4px;border-radius:4px;background:var(--primary);color:#fff;text-decoration:none;overflow:hidden;
white-space:nowrap;text-overflow:ellipsis}.cal-nav{display:flex;justify-content:space-between;align-items:center}
.slots{display:flex;flex-wrap:wrap;gap:8px}
.slots label{border:1px solid #cbd5e1;border-radius:var(--radius);padding:6px 10px;cursor:pointer}"""


def _is_dark(color: str) -> bool:
    c = (color or "").lstrip("#")
    if len(c) != 6:
        return False
    r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
    return 0.299 * r + 0.587 * g + 0.114 * b < 128


def theme_vars(site: Site) -> str:
    t = site.theme
    primary = site.primary_color or (t.primary_color if t else "#2563eb")
    bg = t.background_color if t else "#ffffff"
    dark = _is_dark(bg)
    # surfaces follow the background, so a dark theme never gets white cards with light text
    surface = "color-mix(in srgb,var(--bg) 90%,#fff)" if dark else "#fff"
    line = "color-mix(in srgb,var(--bg) 75%,#fff)" if dark else "#e2e8f0"
    foot = "color-mix(in srgb,var(--bg) 70%,#000)" if dark else "var(--secondary)"
    return (
        f":root{{--surface:{surface};--line:{line};--foot:{foot};"
        f"--tint:color-mix(in srgb,var(--primary) {9 if dark else 5}%,var(--bg));"
        f"{font_vars(t.font if t else 'system-ui')}"
        f"--primary:{primary};--secondary:{t.secondary_color if t else '#0f172a'};"
        f"--bg:{t.background_color if t else '#ffffff'};--text:{t.text_color if t else '#0f172a'};"
        f"--radius:{t.radius if t else 8}px}}"
    )


def csp() -> str:
    return (
        "default-src 'none'; img-src https: http: data:; style-src 'unsafe-inline'; form-action 'self'; "
        "frame-src https://www.youtube-nocookie.com https://player.vimeo.com https://www.openstreetmap.org; "
        "base-uri 'none'; frame-ancestors 'self'"
    )


def _menu_items(site: Site, lang: str, location: str, ctx: dict) -> list[dict]:
    """Menu tree of a location: [{label, href, active, target, children: [...]}], two levels."""
    rows = (
        MenuItem.objects.filter(site=site, location=location, archived_at__isnull=True)
        .select_related("page")
        .order_by("order", "pk")
    )
    nodes: dict[int, dict] = {}
    for m in rows:
        if m.language and m.language != lang:
            continue
        if m.page_id and (m.page.status != "published" or m.page.archived_at):
            continue
        href = f"{ctx['base']}/{m.page.path}" if m.page_id else m.url
        nodes[m.pk] = {
            "label": m.label,
            "href": href,
            "active": bool(m.page_id and m.page.path == ctx["path"].strip("/")),
            "target": ' target="_blank" rel="noopener"' if m.new_tab else "",
            "parent": m.parent_id,
            "children": [],
        }
    top = []
    for n in nodes.values():
        if n["parent"] and n["parent"] in nodes:
            nodes[n["parent"]]["children"].append(n)
        elif not n["parent"]:
            top.append(n)
    return top


def _link(n: dict) -> str:
    active = ' class="active"' if n["active"] else ""
    return f'<a href="{escape(n["href"] or "#")}"{active}{n["target"]}>{escape(n["label"])}</a>'


def _menu(site: Site, lang: str, location: str, ctx: dict) -> str:
    """Header: sub-items open in a drop-down panel (CSS only: hover and keyboard focus). Footer: an item with
    sub-items becomes a column with its heading."""
    items = _menu_items(site, lang, location, ctx)
    if location == "footer" and any(n["children"] for n in items):
        cols = "".join(
            f'<div class="foot-col"><strong>{escape(n["label"])}</strong>'
            f"<ul>{''.join(f'<li>{_link(c)}</li>' for c in n['children'])}</ul></div>"
            if n["children"]
            else f'<div class="foot-col"><ul><li>{_link(n)}</li></ul></div>'
            for n in items
        )
        return f'<div class="foot-cols">{cols}</div>'
    out = []
    for n in items:
        if n["children"]:
            sub = "".join(f"<li>{_link(c)}</li>" for c in n["children"])
            out.append(f'<li class="has-sub">{_link(n)}<ul class="sub">{sub}</ul></li>')
        else:
            out.append(f"<li>{_link(n)}</li>")
    return "<ul>" + "".join(out) + "</ul>"


def _announcement(site: Site, ctx: dict) -> str:
    """Site-wide announcement bar: the site's component whose code is « annonce », above the header."""
    from .models import Component

    c = Component.objects.filter(site=site, code="annonce", archived_at__isnull=True).first()
    if c is None or not c.blocks:
        return ""
    inner = "".join(
        B.TYPES[b["type"]].render(b.get("data") or {}, ctx)
        for b in c.blocks
        if b.get("type") in B.TYPES and b.get("type") != "component" and block_on(b, site)
    )
    return f'<div class="announce" role="note"><div class="wrap">{inner}</div></div>'


def render_blocks(blocks: list, ctx: dict) -> str:
    out = []
    for b in blocks:
        bt = B.TYPES.get(b.get("type"))
        style = b.get("style") or {}
        if bt is None or style.get("hidden"):
            continue
        if not block_on(b, ctx["site"]):
            if not ctx.get("preview"):
                continue
            text = f"Bloc « {escape(bt.label)} » non affiché : son add-on est désactivé pour ce site."
            inner = f'<p class="muted">{text}</p>'
            out.append(
                f'<section class="block" data-block="{escape(b.get("id"))}"><div class="wrap">{inner}</div></section>'
            )
            continue
        try:
            inner = bt.render(b.get("data") or {}, ctx)
        except Exception:  # noqa: BLE001 — one block never breaks the page
            inner = '<p class="muted">Ce bloc n\'a pas pu être affiché.</p>'
        css = []
        if style.get("background"):
            css.append(f"background:{style['background']}")
        if style.get("text_color"):
            css.append(f"color:{style['text_color']}")
        if style.get("padding"):
            css.append(f"--pad:{PAD[style['padding']]}")
        cls = f"block block-{bt.name} {style.get('width', 'normal')}"
        if style.get("align"):
            cls += f" align-{style['align']}"
        anchor = f' id="{escape(style["anchor"])}"' if style.get("anchor") else ""
        tag = f'<span class="block-tag">{escape(b.get("id"))} · {escape(bt.label)}</span>' if ctx.get("preview") else ""
        out.append(
            f'<section class="{cls}"{anchor} data-block="{escape(b.get("id"))}" style="{";".join(css)}">'
            f'{tag}<div class="wrap">{inner}</div></section>'
        )
    return "".join(out)


def document(
    site: Site,
    *,
    title: str,
    body: str,
    ctx: dict,
    description: str = "",
    template: str = "default",
    noindex: bool = False,
    og_image: str = "",
) -> str:
    lang = ctx["lang"]
    t = site.theme
    head = [
        '<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
        f"<title>{escape(title)}</title>",
        f'<meta name="description" content="{escape(description or site.seo_description)}">',
        f'<meta property="og:title" content="{escape(title)}">',
    ]
    if og_image:
        head.append(f'<meta property="og:image" content="{escape(og_image)}">')
    if noindex or ctx.get("preview"):
        head.append('<meta name="robots" content="noindex">')
    if site.favicon_url:
        head.append(f'<link rel="icon" href="{escape(site.favicon_url)}">')
    extra_css = (token_css(t.design) if t else "") + (t.custom_css if t else "")
    head.append(f"<style>{theme_vars(site)}{BASE_CSS}{FORM_CSS}{DESIGN_CSS}{extra_css}</style>")
    bar = (
        '<div class="preview-bar">Aperçu du brouillon — les visiteurs ne voient pas encore ces changements</div>'
        if ctx.get("preview")
        else ""
    )
    if template == "blank":
        page = body
    else:
        logo = f'<img src="{escape(site.logo_url)}" alt="">' if site.logo_url else ""
        header = (
            (
                f'<header class="site"><div class="wrap"><a class="brand" href="{ctx["base"]}/">{logo}'
                f'<span>{escape(site.name)}</span></a><nav class="menu" aria-label="Menu">'
                f"{_menu(site, lang, 'header', ctx)}</nav></div></header>"
            )
            if template == "default"
            else ""
        )
        social = "".join(
            f'<li><a href="{escape(str(v))}" rel="noopener">{escape(k.title())}</a></li>'
            for k, v in (site.social or {}).items()
            if str(v).startswith("http")
        )
        footer = (
            f'<footer class="site"><div class="wrap"><div><strong>{escape(site.name)}</strong><br>'
            f'{escape(site.footer_text)}</div><nav aria-label="Pied de page">{_menu(site, lang, "footer", ctx)}'
            f"</nav><ul>{social}</ul></div></footer>"
        )
        page = (_announcement(site, ctx) if template == "default" else "") + header + f"<main>{body}</main>" + footer
    if site.analytics_url and site.analytics_site_id and not ctx.get("preview"):
        from urllib.parse import quote

        page += (
            f'<img src="{escape(site.analytics_url.rstrip("/"))}/matomo.php?idsite={escape(site.analytics_site_id)}'
            f'&amp;rec=1&amp;action_name={quote(title)}&amp;url={quote(ctx["path"] or "/")}" '
            'alt="" width="1" height="1" style="position:absolute;left:-9999px" '
            'referrerpolicy="no-referrer-when-downgrade">'
        )
    cls = ' class="omni-edit-outline"' if ctx.get("outline") else ""
    return (
        f'<!DOCTYPE html><html lang="{escape(lang)}"><head>{"".join(head)}</head><body{cls}>{bar}{page}</body></html>'
    )


def render_page(page: Page, ctx: dict) -> str:
    preview = ctx.get("preview")
    blocks = page.blocks if preview else page.live_blocks
    title = page.title if preview else page.live_title or page.title
    full = f"{page.seo_title or title} — {page.site.name}" if page.path else (page.site.seo_title or page.site.name)
    return document(
        page.site,
        title=full,
        body=render_blocks(blocks, ctx),
        ctx=ctx,
        description=page.seo_description,
        template=page.template,
        noindex=page.noindex,
        og_image=page.og_image,
    )


def render_post(post: Post, ctx: dict) -> str:
    body = (
        f'<section class="block"><div class="wrap"><article class="post"><h1>{escape(post.title)}</h1>'
        f'<p class="muted">{escape(post.author_name)} · {post.published_at:%d/%m/%Y}</p>'
        f"{B.img(post.cover_url, post.title)}</article></div></section>" + render_blocks(post.blocks, ctx)
    )
    return document(
        post.site,
        title=f"{post.title} — {post.site.name}",
        body=body,
        ctx=ctx,
        description=post.excerpt,
        og_image=post.cover_url,
    )


def render_blog(site: Site, ctx: dict) -> str:
    g = ctx["request"].GET
    title = "Blog" + (f" — #{g['tag']}" if g.get("tag") else "") + (f" — {g['category']}" if g.get("category") else "")
    body = render_blocks(
        [{"id": "blog", "type": "posts", "data": {"title": title, "count": 30, "follow_filters": True}}], ctx
    )
    return document(site, title=f"Blog — {site.name}", body=body, ctx=ctx)


def message_page(site: Site, ctx: dict, text: str, status_title: str = "") -> str:
    body = (
        f'<section class="block align-center"><div class="wrap"><h1>{escape(status_title)}</h1>'
        f"<p>{escape(text)}</p></div></section>"
    )
    return document(site, title=status_title or site.name, body=body, ctx=ctx, noindex=True)


def sitemap(site: Site, base_url: str) -> str:
    rows = [
        f"<url><loc>{escape(base_url)}/{escape(p.path)}</loc>"
        f"<lastmod>{(p.published_at or p.updated_at):%Y-%m-%d}</lastmod></url>"
        for p in Page.objects.filter(site=site, status="published", noindex=False, archived_at__isnull=True)
    ]
    rows += [
        f"<url><loc>{escape(base_url)}/blog/{escape(p.slug)}</loc></url>"
        for p in Post.objects.filter(site=site, status="published", archived_at__isnull=True)
    ]
    return (
        '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(rows)
        + "</urlset>"
    )
