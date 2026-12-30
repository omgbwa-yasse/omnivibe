"""Block types of the page builder (RG03, RG04).

A block is `{"id": "b1x2", "type": "hero", "data": {...}, "style": {...}}`. Each type declares its fields; data
is checked against them on every edit (unknown type or field refused, lengths capped, links http(s), relative
or anchors only). Rendering escapes everything: the only markup allowed in text is a tiny Markdown subset
(**bold**, *italic*, [link](https://…), lists, paragraphs).

Add-ons register their own types with `register()` (shop products, restaurant menu, booking, events…) and the
POST handlers their blocks need with `register_action()`; the module never imports the add-ons.
"""

from __future__ import annotations

import re
import secrets
from collections.abc import Callable
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import quote

from django.utils.html import escape

from omni.vertical import BusinessRuleError

# field kinds: text, rich, url, image, color, int, bool, choice, list (of sub-fields), strings (list of text), ref
Schema = dict[str, Any]


@dataclass
class BlockType:
    name: str
    label: str
    fields: Schema
    render: Callable[[dict, dict], str]
    category: str = "Contenu"
    addon: str = ""
    sample: dict = field(default_factory=dict)
    description: str = ""


TYPES: dict[str, BlockType] = {}
ACTIONS: dict[str, Callable[..., Any]] = {}
# After an online order (shop, restaurant…): add-ons add a line to the thank-you message (e.g. « Pay now »).
ORDER_HOOKS: list[Callable[..., str]] = []
# The site whose form is being handled, for the event handlers of the add-ons (None outside a public site).
current_site: ContextVar[Any] = ContextVar("website_current_site", default=None)


def after_order(kind: str, obj, amount, ctx: dict) -> str:
    """Markdown lines the add-ons add after an order of `kind` (website_shop.order, website_restaurant.order…)."""
    from .addons import code_on

    out = []
    for hook in ORDER_HOOKS:
        if not code_on(hook, ctx["site"]):
            continue
        try:
            if line := hook(kind, obj, amount, ctx):
                out.append(line)
        except Exception:  # noqa: BLE001 — an add-on never breaks the order already placed
            pass
    return ("\n\n" + "\n\n".join(out)) if out else ""


def register(bt: BlockType) -> None:
    TYPES[bt.name] = bt


def register_action(name: str, fn: Callable[..., Any]) -> None:
    """`fn(site, request, ctx) -> dict(message=…, error=…, redirect=…)` for POST /s/<site>/_do/<name>."""
    ACTIONS[name] = fn


def catalog() -> list[dict]:
    """The block library shown in the editor and given to the AI editor (types, fields, samples)."""
    return [
        {
            "type": b.name,
            "label": b.label,
            "category": b.category,
            "addon": b.addon,
            "fields": b.fields,
            "description": b.description,
            "sample": b.sample,
        }
        for b in TYPES.values()
    ]


# ── Validation ────────────────────────────────────────────────────────────────────────────────

COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")
STYLE = {
    "background": "color",
    "text_color": "color",
    "align": ("left", "center", "right"),
    "padding": ("none", "sm", "md", "lg", "xl"),
    "anchor": "text",
    "hidden": "bool",
    "width": ("normal", "wide", "full"),
}


def safe_url(v: str) -> bool:
    v = (v or "").strip()
    return (
        v == "" or v.startswith(("https://", "http://", "/", "#", "mailto:", "tel:")) and not v.lower().startswith("//")
    )


def new_id() -> str:
    return "b" + secrets.token_hex(3)


def _check_value(kind, v, path: str):
    def bad(msg):
        raise BusinessRuleError("RG04", f"{path}: {msg}", "blocks")

    if isinstance(kind, tuple):
        if v not in kind:
            bad(f"choose among {', '.join(kind)}")
        return v
    if isinstance(kind, dict):  # list of sub-objects
        if not isinstance(v, list):
            bad("expected a list")
        if len(v) > 60:
            bad("at most 60 items")
        return [
            {k: _check_value(kind[k], x.get(k), f"{path}[{i}].{k}") for k in kind if x.get(k) is not None}
            if isinstance(x, dict)
            else bad("expected objects")
            for i, x in enumerate(v)
        ]
    if kind == "bool":
        return bool(v)
    if kind == "int":
        try:
            n = int(v)
        except (TypeError, ValueError):
            bad("expected a whole number")
        if not 0 <= n <= 10000:
            bad("out of range")
        return n
    if kind == "strings":
        if not isinstance(v, list):
            bad("expected a list of texts")
        return [str(x)[:300] for x in v[:60]]
    s = "" if v is None else str(v)
    if kind in ("url", "image") and not safe_url(s):
        bad("links start with https://, / or #")
    if kind == "color" and s and not COLOR.match(s):
        bad("colour expected as #rrggbb")
    if kind == "icon" and s:
        s = EMOJI.get(s.strip(), s.strip().lower())
        if s not in lucide():
            bad("Lucide icon name expected (e.g. truck, shopping-cart, map-pin): see lucide.dev/icons")
    return s[: 5000 if kind == "rich" else 500]


def clean_block(block: dict) -> dict:
    """RG04 — one block checked against its type; returns the stored form."""
    if not isinstance(block, dict):
        raise BusinessRuleError("RG04", "A block is an object {type, data}.", "blocks")
    bt = TYPES.get(str(block.get("type")))
    if bt is None:
        raise BusinessRuleError(
            "RG04", f"Unknown block type « {block.get('type')} ». Known: {', '.join(TYPES)}.", "blocks"
        )
    data = block.get("data") or {}
    if not isinstance(data, dict):
        raise BusinessRuleError("RG04", "data must be an object.", "blocks")
    unknown = set(data) - set(bt.fields)
    if unknown:
        raise BusinessRuleError(
            "RG04",
            f"{bt.name}: unknown field(s) {', '.join(sorted(unknown))}; fields: {', '.join(bt.fields)}.",
            "blocks",
        )
    style = block.get("style") or {}
    if not isinstance(style, dict) or set(style) - set(STYLE):
        raise BusinessRuleError("RG04", f"style keys: {', '.join(STYLE)}.", "blocks")
    return {
        "id": str(block.get("id") or new_id())[:12],
        "type": bt.name,
        "data": {k: _check_value(bt.fields[k], v, f"{bt.name}.{k}") for k, v in data.items() if v is not None},
        "style": {k: _check_value(STYLE[k], v, f"style.{k}") for k, v in style.items() if v not in (None, "")},
    }


def clean_blocks(blocks) -> list[dict]:
    if not isinstance(blocks, list):
        raise BusinessRuleError("RG04", "blocks must be a list.", "blocks")
    if len(blocks) > 200:
        raise BusinessRuleError("RG04", "At most 200 blocks per page.", "blocks")
    out = [clean_block(b) for b in blocks]
    ids = [b["id"] for b in out]
    if len(ids) != len(set(ids)):
        raise BusinessRuleError("RG04", "Two blocks share the same id.", "blocks")
    return out


# ── Rendering helpers ─────────────────────────────────────────────────────────────────────────


def md(text: str) -> str:
    """Escaped text with **bold**, *italic*, [link](url), « - » lists and blank-line paragraphs."""
    out = []
    for para in re.split(r"\n\s*\n", (text or "").strip()):
        lines = para.splitlines()
        if lines and all(re.match(r"^\s*[-*] ", x) for x in lines):
            items = [_inline(re.sub(r"^\s*[-*] ", "", x)) for x in lines]
            out.append("<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>")
        elif para.strip():
            out.append("<p>" + "<br>".join(_inline(x) for x in lines) + "</p>")
    return "".join(out)


def _inline(s: str) -> str:
    s = escape(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*(?!\s)(.+?)\*", r"<em>\1</em>", s)

    def link(m):
        url = m.group(2).replace("&amp;", "&")
        return f'<a href="{escape(url)}">{m.group(1)}</a>' if safe_url(url) else m.group(1)

    return re.sub(r"\[(.+?)\]\((\S+?)\)", link, s)


def e(v) -> str:
    return escape("" if v is None else str(v))


def button(label, link, cls="btn") -> str:
    if not label:
        return ""
    return f'<a class="{cls}" href="{e(link or "#")}">{e(label)}</a>'


def img(src, alt="", cls="") -> str:
    if not src:
        return ""
    return f'<img src="{e(src)}" alt="{e(alt)}" loading="lazy"' + (f' class="{cls}"' if cls else "") + ">"


def heading(d: dict, key: str = "title", tag: str = "h2") -> str:
    return f"<{tag}>{e(d[key])}</{tag}>" if d.get(key) else ""


# ── Helpers for the add-on blocks ─────────────────────────────────────────────────────────────


def post_form(ctx: dict, action: str, inner: str, submit: str, extra_query: str = "") -> str:
    """A form posting to /_do/<action> and coming back to the current page (no script)."""
    nxt = quote(ctx["path"])
    return (
        f'<form class="omni-form" method="post" action="{ctx["base"]}/_do/{e(action)}?next={nxt}{extra_query}">'
        '<input type="text" name="_hp" value="" tabindex="-1" autocomplete="off" '
        'style="position:absolute;left:-9999px" aria-hidden="true">'
        f'{inner}<button type="submit">{e(submit)}</button></form>'
    )


def flash(ctx: dict, action: str) -> str:
    out = (ctx.get("action_state") or {}).get(action) or {}
    if out.get("error"):
        return f'<p class="omni-err" role="alert">{e(out["error"])}</p>'
    if out.get("message"):
        return f'<div class="omni-form-done" role="status">{md(out["message"])}</div>'
    return ""


def field(name: str, label: str, kind: str = "text", required: bool = False, value: str = "", extra: str = "") -> str:
    req = " required" if required else ""
    if kind == "textarea":
        ctrl = f'<textarea id="f_{e(name)}" name="{e(name)}" rows="3"{req}>{e(value)}</textarea>'
    else:
        ctrl = f'<input id="f_{e(name)}" type="{e(kind)}" name="{e(name)}" value="{e(value)}"{extra}{req}>'
    return f'<div class="omni-field"><label for="f_{e(name)}">{e(label)}{" *" if required else ""}</label>{ctrl}</div>'


def select(name: str, label: str, options: list[tuple[str, str]], required: bool = True, value: str = "") -> str:
    opts = "".join(
        f'<option value="{e(v)}"{" selected" if str(v) == str(value) else ""}>{e(t)}</option>' for v, t in options
    )
    return (
        f'<div class="omni-field"><label for="f_{e(name)}">{e(label)}</label><select id="f_{e(name)}" '
        f'name="{e(name)}"{" required" if required else ""}>{opts}</select></div>'
    )


def money_text(amount, currency: str = "XAF") -> str:
    from decimal import Decimal

    v = Decimal(str(amount or 0))
    txt = f"{v:,.0f}" if v == v.to_integral_value() else f"{v:,.2f}"
    return f"{txt.replace(',', ' ')} {currency}"


def honeypot_filled(request) -> bool:
    return bool(request.POST.get("_hp", "").strip())


# ── Core block types ──────────────────────────────────────────────────────────────────────────

ALIGN = ("left", "center", "right")


def _hero(d, ctx):
    lead = f"<p class=lead>{e(d['subtitle'])}</p>" if d.get("subtitle") else ""
    bg = (
        f" style=\"background-image:linear-gradient(100deg,rgba(0,0,0,.78),rgba(0,0,0,.35) 55%,rgba(0,0,0,.12)),"
        f"url('{e(d['image'])}')\""
        if d.get("image")
        else ""
    )
    return (
        f'<div class="hero{" hero-img" if d.get("image") else ""}"{bg}>{heading(d, "title", "h1")}'
        f"{lead}"
        f'<div class="actions">{button(d.get("button_label"), d.get("button_link"))}'
        f"{button(d.get('button2_label'), d.get('button2_link'), 'btn btn-ghost')}</div></div>"
    )


def _text(d, ctx):
    return heading(d) + md(d.get("body", ""))


def _image(d, ctx):
    tag = img(d.get("image"), d.get("alt"))
    if d.get("link"):
        tag = f'<a href="{e(d["link"])}">{tag}</a>'
    cap = f"<figcaption>{e(d['caption'])}</figcaption>" if d.get("caption") else ""
    return f"<figure>{tag}{cap}</figure>"


def _gallery(d, ctx):
    return (
        heading(d)
        + '<div class="grid g3">'
        + "".join(f"<figure>{img(i.get('image'), i.get('alt'))}</figure>" for i in d.get("images", []))
        + "</div>"
    )


# ── Icons: the Lucide library (frontend/node_modules/lucide-react → lucide.json), drawn inline as SVG ──────

_LUCIDE: dict | None = None
EMOJI = {
    "🚚": "truck", "📱": "smartphone", "↩️": "undo-2", "🤝": "handshake", "⚡": "zap", "📍": "map-pin",
    "✉️": "mail", "📞": "phone", "🕑": "clock", "📅": "calendar", "✈️": "plane", "📡": "rss", "🛒": "shopping-cart",
    "⭐": "star", "❤️": "heart", "✅": "circle-check", "🔒": "lock", "💳": "credit-card", "🎁": "gift",
    "🏠": "house", "👥": "users", "📦": "package", "🌍": "globe", "💬": "message-circle", "⏱️": "timer",
}  # fmt: skip


def lucide() -> dict:
    global _LUCIDE
    if _LUCIDE is None:
        import json
        from pathlib import Path

        _LUCIDE = json.loads((Path(__file__).with_name("lucide.json")).read_text(encoding="utf-8"))
    return _LUCIDE


def icon(name: str, size: int = 20, cls: str = "ico", label: str = "") -> str:
    """Inline SVG of a Lucide icon (kebab-case name, e.g. « shopping-cart »); unknown names render nothing."""
    name = EMOJI.get((name or "").strip(), (name or "").strip().lower())
    node = lucide().get(name)
    if not node:
        return ""
    inner = "".join(
        f"<{tag} " + " ".join(f'{k}="{escape(str(v))}"' for k, v in attrs.items()) + "/>" for tag, attrs in node
    )
    aria = f' role="img" aria-label="{escape(label)}"' if label else ' aria-hidden="true"'
    return (
        f'<svg class="{cls}" xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" '
        f'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"{aria}>'
        f"{inner}</svg>"
    )


def _icon(i):
    if not i.get("icon"):
        return ""
    svg = icon(i["icon"], 32)
    return f"<div class=icon>{svg}</div>" if svg else ""


def _features(d, ctx):
    cols = d.get("columns") or 3
    return (
        heading(d)
        + (f"<p class=lead>{e(d['intro'])}</p>" if d.get("intro") else "")
        + f'<div class="grid g{min(max(int(cols), 1), 4)}">'
        + "".join(
            f'<div class="card">{_icon(i)}'
            f"{img(i.get('image'), i.get('title'))}<h3>{e(i.get('title'))}</h3>{md(i.get('text', ''))}"
            f"{button(i.get('button_label'), i.get('button_link'), 'link')}</div>"
            for i in d.get("items", [])
        )
        + "</div>"
    )


def _cta(d, ctx):
    return (
        f'<div class="cta">{heading(d)}{md(d.get("text", ""))}'
        f'<div class="actions">{button(d.get("button_label"), d.get("button_link"))}</div></div>'
    )


def _faq(d, ctx):
    return heading(d) + "".join(
        f"<details><summary>{e(i.get('question'))}</summary>{md(i.get('answer', ''))}</details>"
        for i in d.get("items", [])
    )


def _testimonials(d, ctx):
    return (
        heading(d)
        + '<div class="grid g3">'
        + "".join(
            f'<blockquote class="card">{md(i.get("quote", ""))}<footer>{img(i.get("photo"), i.get("author"), "avatar")}'
            f"<strong>{e(i.get('author'))}</strong> {e(i.get('role'))}</footer></blockquote>"
            for i in d.get("items", [])
        )
        + "</div>"
    )


def _pricing(d, ctx):
    return (
        heading(d)
        + '<div class="grid g3">'
        + "".join(
            f'<div class="card price{" highlight" if i.get("highlight") else ""}"><h3>{e(i.get("name"))}</h3>'
            f'<p class="amount">{e(i.get("price"))}<small> {e(i.get("period"))}</small></p>'
            f"<ul>{''.join(f'<li>{e(x)}</li>' for x in i.get('features', []))}</ul>"
            f"{button(i.get('button_label'), i.get('button_link'))}</div>"
            for i in d.get("items", [])
        )
        + "</div>"
    )


def _stats(d, ctx):
    return (
        heading(d)
        + '<div class="grid g4 stats">'
        + "".join(
            f"<div><strong>{e(i.get('value'))}</strong><span>{e(i.get('label'))}</span></div>"
            for i in d.get("items", [])
        )
        + "</div>"
    )


def _team(d, ctx):
    return (
        heading(d)
        + '<div class="grid g4">'
        + "".join(
            f'<div class="card person">{img(i.get("photo"), i.get("name"), "avatar")}<h3>{e(i.get("name"))}</h3>'
            f"<p>{e(i.get('role'))}</p></div>"
            for i in d.get("items", [])
        )
        + "</div>"
    )


def _logos(d, ctx):
    return (
        heading(d)
        + '<div class="logos">'
        + "".join(img(i.get("image"), i.get("alt")) for i in d.get("images", []))
        + "</div>"
    )


def _quote(d, ctx):
    return f'<blockquote class="big">{md(d.get("text", ""))}<footer>{e(d.get("author"))}</footer></blockquote>'


def _video(d, ctx):
    url = d.get("url", "")
    m = re.search(r"(?:youtube\.com/watch\?v=|youtu\.be/)([\w-]{6,20})", url)
    v = re.search(r"vimeo\.com/(\d+)", url)
    src = (
        f"https://www.youtube-nocookie.com/embed/{m.group(1)}"
        if m
        else f"https://player.vimeo.com/video/{v.group(1)}"
        if v
        else ""
    )
    if not src:
        return '<p class="muted">Vidéo : collez un lien YouTube ou Vimeo.</p>'
    return (
        heading(d) + f'<div class="video"><iframe src="{e(src)}" title="{e(d.get("title") or "Vidéo")}" '
        f'allowfullscreen loading="lazy"></iframe></div>'
    )


def _map(d, ctx):
    q = d.get("address") or ctx["site"].address
    if not q:
        return '<p class="muted">Carte : indiquez une adresse.</p>'
    link = f'<p><a href="https://www.openstreetmap.org/search?query={quote(q)}">{icon("map-pin", 18)} {e(q)}</a></p>'
    try:
        lat, lon = float(d.get("lat") or ""), float(d.get("lon") or "")
    except ValueError:
        # OpenStreetMap only embeds a map from coordinates: without them, a plain link (never an empty frame)
        return heading(d) + f'<div class="map">{link}</div>'
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return heading(d) + f'<div class="map">{link}</div>'
    box = f"{lon - 0.01:.5f},{lat - 0.006:.5f},{lon + 0.01:.5f},{lat + 0.006:.5f}"
    return heading(d) + (
        f'<div class="map"><iframe title="Carte : {e(q)}" loading="lazy" src="https://www.openstreetmap.org/'
        f'export/embed.html?bbox={box}&amp;layer=mapnik&amp;marker={lat:.5f},{lon:.5f}" '
        f'style="height:{int(d.get("height") or 320)}px"></iframe>{link}</div>'
    )


def _contact(d, ctx):
    s = ctx["site"]
    rows = [
        f"<li>{icon('map-pin')} {e(s.address)}</li>" if s.address else "",
        f'<li>{icon("mail")} <a href="mailto:{e(s.contact_email)}">{e(s.contact_email)}</a></li>'
        if s.contact_email
        else "",
        f'<li>{icon("phone")} <a href="tel:{e(s.contact_phone)}">{e(s.contact_phone)}</a></li>'
        if s.contact_phone
        else "",
        f"<li>{icon('clock')} {e(d['hours'])}</li>" if d.get("hours") else "",
    ]
    return heading(d) + md(d.get("text", "")) + f'<ul class="contact">{"".join(rows)}</ul>'


def _spacer(d, ctx):
    return f'<div style="height:{min(int(d.get("size") or 40), 400)}px"></div>'


def _divider(d, ctx):
    return "<hr>"


def _columns(d, ctx):
    return (
        heading(d)
        + '<div class="grid g2">'
        + "".join(
            f"<div>{heading(c, 'title', 'h3')}{md(c.get('body', ''))}{img(c.get('image'), c.get('title'))}</div>"
            for c in d.get("columns", [])
        )
        + "</div>"
    )


def _posts(d, ctx):
    from .models import Post

    qs = Post.objects.filter(site=ctx["site"], status="published", archived_at__isnull=True)
    g = ctx["request"].GET if d.get("follow_filters") else {}
    category = g.get("category") or d.get("category")
    if category:
        qs = qs.filter(category__code=category)
    tag = g.get("tag") or d.get("tag")
    if tag:
        qs = qs.filter(tags__icontains=f'"{tag}"')
    items = list(qs[: int(d.get("count") or 3)])
    if not items:
        return heading(d) + '<p class="muted">Aucun article pour le moment.</p>'
    return (
        heading(d)
        + '<div class="grid g3">'
        + "".join(
            f'<article class="card">{img(p.cover_url, p.title)}'
            f'<h3><a href="{ctx["base"]}/blog/{e(p.slug)}">{e(p.title)}</a>'
            f"</h3><p>{e(p.excerpt)}</p><small>{p.published_at:%d/%m/%Y}</small>{_tag_links(p.tags, ctx)}</article>"
            if p.published_at
            else ""
            for p in items
        )
        + "</div>"
    )


def _tag_links(tags, ctx) -> str:
    if not tags:
        return ""
    from .models import PostTag

    names = dict(PostTag.objects.filter(entity_id=ctx["site"].entity_id, code__in=tags).values_list("code", "name"))
    return (
        '<p class="tags">'
        + " ".join(f'<a class="tag" href="{ctx["base"]}/blog?tag={e(t)}">#{e(names.get(t, t))}</a>' for t in tags[:6])
        + "</p>"
    )


def _component(d, ctx):
    """A reusable component of the site, rendered in place (one level only)."""
    from .models import Component
    from .render import render_blocks

    if ctx.get("_in_component"):
        return ""
    c = Component.objects.filter(site=ctx["site"], code=d.get("code") or "", archived_at__isnull=True).first()
    if c is None:
        return '<p class="muted">Composant introuvable : créez-le dans Site web → Composants réutilisables.</p>'
    return render_blocks(c.blocks or [], {**ctx, "_in_component": True})


def _carousel(d, ctx):
    """Slides that scroll sideways (CSS scroll-snap, no script); arrows are anchors to each slide."""
    slides = [x for x in d.get("slides") or [] if x.get("image") or x.get("title")]
    if not slides:
        return heading(d) + '<p class="muted">Ajoutez des diapositives.</p>'
    ctx["_carousels"] = ctx.get("_carousels", 0) + 1
    uid = f"car{ctx['_carousels']}"
    out = []
    for i, x in enumerate(slides):
        bg = f' style="background-image:url({e(x["image"])})"' if x.get("image") and safe_url(x["image"]) else ""
        link = button(x.get("button_label"), x.get("button_link")) if x.get("button_label") else ""
        prev_i, next_i = (i - 1) % len(slides), (i + 1) % len(slides)
        out.append(
            f'<div class="slide" id="{uid}-{i}"{bg}><div class="slide-text"><h2>{e(x.get("title"))}</h2>'
            f"{md(x.get('text', ''))}{link}</div>"
            f'<a class="nav prev" href="#{uid}-{prev_i}" aria-label="Précédent">{icon("chevron-left", 40)}</a>'
            f'<a class="nav next" href="#{uid}-{next_i}" aria-label="Suivant">{icon("chevron-right", 40)}</a></div>'
        )
    return heading(d) + f'<div class="carousel" style="--h:{int(d.get("height") or 420)}px">{"".join(out)}</div>'


def _tag_cloud(d, ctx):
    from collections import Counter

    from .models import Post, PostTag

    counts = Counter()
    for tags in Post.objects.filter(site=ctx["site"], status="published", archived_at__isnull=True).values_list(
        "tags", flat=True
    ):
        counts.update(tags or [])
    if not counts:
        return heading(d) + '<p class="muted">Aucune étiquette pour le moment.</p>'
    names = dict(PostTag.objects.filter(entity_id=ctx["site"].entity_id, code__in=counts).values_list("code", "name"))
    top = max(counts.values())
    links = " ".join(
        f'<a class="tag" style="font-size:{0.85 + 0.6 * n / top:.2f}rem" href="{ctx["base"]}/blog?tag={e(code)}">'
        f"{e(names.get(code, code))} <small>({n})</small></a>"
        for code, n in sorted(counts.items(), key=lambda kv: -kv[1])[: int(d.get("count") or 30)]
    )
    return heading(d) + f'<p class="tags">{links}</p>'


def _categories(d, ctx):
    from django.db.models import Count, Q

    from .models import PostCategory

    rows = (
        PostCategory.objects.filter(entity_id=ctx["site"].entity_id, is_active=True)
        .annotate(n=Count("posts", filter=Q(posts__site=ctx["site"], posts__status="published")))
        .filter(n__gt=0)
        .order_by("order")
    )
    items = "".join(
        f'<li><a href="{ctx["base"]}/blog?category={e(c.code)}">{e(c.name)}</a> <small>({c.n})</small></li>'
        for c in rows
    )
    return heading(d) + (f'<ul class="cat-list">{items}</ul>' if items else '<p class="muted">Aucune catégorie.</p>')


LINK = {"button_label": "text", "button_link": "url"}
for bt in [
    BlockType(
        "hero",
        "Bannière d'accueil",
        {"title": "text", "subtitle": "text", "image": "image", **LINK, "button2_label": "text", "button2_link": "url"},
        _hero,
        "Mise en page",
        sample={
            "title": "Bienvenue",
            "subtitle": "Votre accroche",
            "button_label": "Nous contacter",
            "button_link": "#contact",
        },
    ),
    BlockType(
        "text",
        "Texte",
        {"title": "text", "body": "rich"},
        _text,
        sample={"title": "À propos", "body": "Votre texte. **Gras**, *italique*, [lien](https://exemple.cm)."},
    ),
    BlockType("image", "Image", {"image": "image", "alt": "text", "caption": "text", "link": "url"}, _image, "Médias"),
    BlockType("gallery", "Galerie", {"title": "text", "images": {"image": "image", "alt": "text"}}, _gallery, "Médias"),
    BlockType("video", "Vidéo (YouTube, Vimeo)", {"title": "text", "url": "url"}, _video, "Médias"),
    BlockType(
        "features",
        "Atouts / services",
        {
            "title": "text",
            "intro": "text",
            "columns": "int",
            "items": {"icon": "icon", "image": "image", "title": "text", "text": "rich", **LINK},
        },
        _features,
        sample={"title": "Nos services", "columns": 3, "items": [{"icon": "zap", "title": "Rapide", "text": "…"}]},
    ),
    BlockType(
        "columns",
        "Colonnes",
        {"title": "text", "columns": {"title": "text", "body": "rich", "image": "image"}},
        _columns,
        "Mise en page",
    ),
    BlockType(
        "cta",
        "Appel à l'action",
        {"title": "text", "text": "rich", **LINK},
        _cta,
        sample={"title": "Prêt à commencer ?", "button_label": "Contactez-nous", "button_link": "#contact"},
    ),
    BlockType("faq", "Questions fréquentes", {"title": "text", "items": {"question": "text", "answer": "rich"}}, _faq),
    BlockType(
        "testimonials",
        "Témoignages",
        {"title": "text", "items": {"quote": "rich", "author": "text", "role": "text", "photo": "image"}},
        _testimonials,
    ),
    BlockType(
        "pricing",
        "Tarifs",
        {
            "title": "text",
            "items": {
                "name": "text",
                "price": "text",
                "period": "text",
                "features": "strings",
                "highlight": "bool",
                **LINK,
            },
        },
        _pricing,
    ),
    BlockType("stats", "Chiffres clés", {"title": "text", "items": {"value": "text", "label": "text"}}, _stats),
    BlockType("team", "Équipe", {"title": "text", "items": {"name": "text", "role": "text", "photo": "image"}}, _team),
    BlockType(
        "logos",
        "Logos (partenaires, clients)",
        {"title": "text", "images": {"image": "image", "alt": "text"}},
        _logos,
        "Médias",
    ),
    BlockType("quote", "Citation", {"text": "rich", "author": "text"}, _quote),
    BlockType("contact", "Coordonnées", {"title": "text", "text": "rich", "hours": "text"}, _contact, "Contact"),
    BlockType(
        "map",
        "Carte",
        {"title": "text", "address": "text", "lat": "text", "lon": "text", "height": "int"},
        _map,
        "Contact",
    ),
    BlockType(
        "posts",
        "Derniers articles du blog",
        {"title": "text", "count": "int", "category": "text", "tag": "text", "follow_filters": "bool"},
        _posts,
        "Blog",
    ),
    BlockType(
        "component",
        "Composant réutilisable",
        {"code": "text"},
        _component,
        "Mise en page",
        description="Pose un composant enregistré (Site web → Composants réutilisables) par son code.",
    ),
    BlockType(
        "carousel",
        "Carrousel",
        {
            "title": "text",
            "height": "int",
            "slides": {"image": "image", "title": "text", "text": "rich", **LINK},
        },
        _carousel,
        "Médias",
        sample={
            "slides": [
                {
                    "title": "Nouvelle collection",
                    "text": "Découvrez nos nouveautés.",
                    "button_label": "Voir",
                    "button_link": "/boutique",
                },
                {"title": "Livraison offerte", "text": "Dès 50 000 FCFA d'achat."},
            ]
        },
    ),
    BlockType("tag_cloud", "Nuage d'étiquettes", {"title": "text", "count": "int"}, _tag_cloud, "Blog"),
    BlockType("post_categories", "Catégories du blog", {"title": "text"}, _categories, "Blog"),
    BlockType("spacer", "Espace", {"size": "int"}, _spacer, "Mise en page"),
    BlockType("divider", "Séparateur", {}, _divider, "Mise en page"),
]:
    register(bt)
