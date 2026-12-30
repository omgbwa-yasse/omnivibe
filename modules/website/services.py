"""Rules of module 130 Site web (docs/02-fonctionnalites.md).

RG01 — a page's path is built from its parents' addresses; it is unique per site and language; an empty address
       is the home page. A page cannot be its own ancestor.
RG02 — visitors see `live_blocks` only; the draft (`blocks`) is shown by a signed preview link (P02 minutes).
RG03 — every change of the draft writes a revision (at most P03 kept per page); undo restores the previous one.
RG04 — blocks are checked against their type (blocks.py); links are http(s), relative or anchors; no raw HTML.
RG05 — a site goes online only with a published home page; offline shows the maintenance message.
RG06 — a scheduled page goes online at `publish_at` (task website_publish_due).
RG07 — theme colours are #rrggbb; additional CSS cannot load anything (no url(, @import, expression, </style).
RG08 — old addresses are redirected (301/302) and counted; visits are counted per day and path, without cookies.
"""

from __future__ import annotations

import datetime as dt
import re

from django.core import signing
from django.db import IntegrityError, OperationalError, transaction
from django.db.models import F
from django.utils import timezone
from django.utils.text import slugify
from django.utils.translation import gettext as _

from omni.core.settings import get_setting
from omni.vertical import BusinessRuleError, declare, emit, payload, require

from . import addons
from . import blocks as B
from .models import MenuItem, Page, PageRevision, PageView, Post, Redirect, Site, Theme

M = "website"
declare(M, ["website.page.edited"])
COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")


def _p(key, entity_id):
    return get_setting(M, key, entity=entity_id)


# ── Theme and site ────────────────────────────────────────────────────────────────────────────


def check_theme(t: Theme) -> None:
    for f in ("primary_color", "secondary_color", "background_color", "text_color"):
        require(bool(COLOR.match(getattr(t, f) or "")), "RG07", _("Colour expected as #rrggbb."), f)
    css = (t.custom_css or "").lower()
    require(
        not re.search(r"url\s*\(|@import|expression\s*\(|</style|javascript:|behavior\s*:", css),
        "RG07",
        _("The additional CSS cannot load files or scripts."),
        "custom_css",
    )
    require(t.radius <= 40, "RG07", _("Corner radius at most 40 px."), "radius")
    from .design import check_tokens

    msg = check_tokens(t.design or {})
    require(not msg, "RG07", msg, "design")


def check_site(s: Site) -> None:
    if s.primary_color:
        require(bool(COLOR.match(s.primary_color)), "RG07", _("Colour expected as #rrggbb."), "primary_color")
    for f in ("logo_url", "favicon_url"):
        require(B.safe_url(getattr(s, f)), "RG04", _("Links start with https:// or /."), f)
    require(isinstance(s.languages, list) and isinstance(s.social, dict), "RG04", _("Invalid languages or networks."))
    require(
        not s.analytics_url or s.analytics_url.startswith("https://"),
        "RG04",
        _("The statistics address starts with https://."),
        "analytics_url",
    )
    require(
        not s.analytics_site_id or s.analytics_site_id.isdigit(),
        "RG04",
        _("The Matomo site id is a number."),
        "analytics_site_id",
    )
    for v in s.social.values():
        require(B.safe_url(str(v)) or str(v).startswith("+"), "RG04", _("Social links start with https://."), "social")
    s.domain = (s.domain or "").strip().lower().removeprefix("https://").removeprefix("http://").strip("/")


def guard_online(site: Site, actor, data) -> None:
    require(
        bool(site.home_page_id) and site.home_page.status == "published",
        "RG05",
        _("Publish a home page first (page with an empty address)."),
    )


def effect_online(site: Site, actor, data) -> None:
    site.published_at = site.published_at or timezone.now()


def preview_token(obj, minutes: int | None = None) -> str:
    return signing.dumps({"site": obj.pk if isinstance(obj, Site) else obj.site_id}, salt="website.preview")


def read_preview(token: str, site: Site) -> bool:
    try:
        data = signing.loads(
            token, salt="website.preview", max_age=int(_p("preview.minutes", site.entity_id) or 60) * 60
        )
    except signing.BadSignature:
        return False
    return data.get("site") == site.pk


def preview_link(site: Site, actor=None, data=None) -> dict:
    """RG02 — signed link to the site with its drafts (for the editor and to share a review)."""
    return {
        "url": f"/s/{site.slug}/?preview={preview_token(site)}",
        "token": preview_token(site),
        "public_url": f"/s/{site.slug}/",
    }


# ── Pages ─────────────────────────────────────────────────────────────────────────────────────


def compute_path(page: Page) -> str:
    parts, seen, p = [], set(), page
    while p is not None:
        if p.pk and p.pk in seen:
            raise BusinessRuleError("RG01", _("A page cannot be its own parent."), "parent")
        seen.add(p.pk)
        if p.slug:
            parts.append(p.slug)
        p = p.parent
    return "/".join(reversed(parts))


def prepare_page(page: Page) -> None:
    """validate hook of the resource (and of every service saving a page)."""
    if page.parent_id:
        require(page.parent.site_id == page.site_id, "RG01", _("The parent page belongs to another site."), "parent")
    if page.slug == "" and page.title and page.parent_id:
        page.slug = slugify(page.title)[:80]
    page.path = compute_path(page)
    page.blocks = B.clean_blocks(page.blocks or [])
    clash = Page.objects.filter(
        site_id=page.site_id, language=page.language, path=page.path, archived_at__isnull=True
    ).exclude(pk=page.pk)
    require(not clash.exists(), "RG01", _("Another page already has this address."), "slug")
    if page.translation_of_id:
        require(page.translation_of.site_id == page.site_id, "RG01", _("Translation of a page of another site."))


def validate_page(page: Page) -> None:
    """validate hook of the resource: also refuses the new blocks of an add-on that is off for the site."""
    prepare_page(page)
    _check_addons(page.site, page)


def _check_addons(site: Site, obj) -> None:
    before = type(obj).objects.filter(pk=obj.pk).values_list("blocks", flat=True).first() if obj.pk else None
    addons.check_new_blocks(site, obj.blocks, before)


def _revision(page: Page, *, actor, note: str, by_ai: bool = False) -> None:
    page.version += 1
    PageRevision.objects.create(
        entity_id=page.entity_id,
        page=page,
        version=page.version,
        title=page.title,
        blocks=page.blocks,
        note=note[:300],
        by_ai=by_ai,
        created_by=actor,
    )
    keep = int(_p("revisions.keep", page.entity_id) or 50)
    old = list(PageRevision.objects.filter(page=page).order_by("-version").values_list("pk", flat=True)[keep:])
    if old:
        PageRevision.objects.filter(pk__in=old).delete()


def _ai(actor, data) -> bool:
    return bool((data or {}).get("by_ai"))


@transaction.atomic
def _save_draft(page: Page, actor, note: str, data=None) -> dict:
    page.blocks = B.clean_blocks(page.blocks)
    if hasattr(page, "updated_by_id"):
        page.updated_by = actor
    _revision(page, actor=actor, note=note, by_ai=_ai(actor, data))
    page.save()
    emit("website.page.edited", payload(page, actor, site_id=page.site_id, version=page.version, note=note))
    return {
        "id": page.pk,
        "version": page.version,
        "blocks": page.blocks,
        "note": note,
        "preview": preview_link(page.site)["url"],
    }


def _locked(page: Page) -> Page:
    return Page.objects.select_for_update().get(pk=page.pk)


def _index(page: Page, block_id: str) -> int:
    for i, b in enumerate(page.blocks):
        if b.get("id") == block_id:
            return i
    raise BusinessRuleError(
        "RG04",
        _("No block %(id)s on this page. Blocks: %(ids)s")
        % {"id": block_id, "ids": ", ".join(f"{b['id']}={b['type']}" for b in page.blocks) or "—"},
        "block",
    )


def _as_dict(v, name):
    if v in (None, ""):
        return {}
    if isinstance(v, str):
        import json

        try:
            v = json.loads(v)
        except ValueError:
            raise BusinessRuleError("RG04", f"{name}: JSON object expected.", name) from None
    require(isinstance(v, dict), "RG04", f"{name}: object expected.", name)
    return v


def add_block(page: Page, actor, data) -> dict:
    """F05 — add a block (`type`, `data`, `style`) after block `after` (or at `position`, default: the end)."""
    page = _locked(page)
    block = B.clean_block(
        {
            "type": data.get("type"),
            "data": _as_dict(data.get("data"), "data"),
            "style": _as_dict(data.get("style"), "style"),
        }
    )
    if not block["data"] and B.TYPES[block["type"]].sample:
        block["data"] = B.clean_block({"type": block["type"], "data": B.TYPES[block["type"]].sample})["data"]
    if data.get("after"):
        pos = _index(page, str(data["after"])) + 1
    elif data.get("position") not in (None, ""):
        pos = max(0, min(int(data["position"]), len(page.blocks)))
    else:
        pos = len(page.blocks)
    addons.check_new_blocks(page.site, [*page.blocks, block], page.blocks)
    page.blocks.insert(pos, block)
    out = _save_draft(page, actor, data.get("note") or f"Ajout du bloc {block['type']}", data)
    out["block_id"] = block["id"]
    return out


def update_block(page: Page, actor, data) -> dict:
    """F05 — merge `data` (and `style`) into block `block`; `replace=true` replaces the whole data."""
    page = _locked(page)
    i = _index(page, str(data.get("block")))
    b = page.blocks[i]
    new = _as_dict(data.get("data"), "data")
    style = _as_dict(data.get("style"), "style")
    merged = new if data.get("replace") else {**b.get("data", {}), **new}
    merged = {k: v for k, v in merged.items() if v is not None}
    page.blocks[i] = B.clean_block(
        {"id": b["id"], "type": data.get("type") or b["type"], "data": merged, "style": {**b.get("style", {}), **style}}
    )
    addons.check_new_blocks(page.site, [page.blocks[i]], [b])
    return _save_draft(page, actor, data.get("note") or f"Modification du bloc {b['type']}", data)


def move_block(page: Page, actor, data) -> dict:
    page = _locked(page)
    i = _index(page, str(data.get("block")))
    b = page.blocks.pop(i)
    if data.get("direction") in ("up", "down"):
        to = i - 1 if data["direction"] == "up" else i + 1
    else:
        to = int(data.get("position", i))
    page.blocks.insert(max(0, min(to, len(page.blocks))), b)
    return _save_draft(page, actor, data.get("note") or f"Déplacement du bloc {b['type']}", data)


def remove_block(page: Page, actor, data) -> dict:
    page = _locked(page)
    b = page.blocks.pop(_index(page, str(data.get("block"))))
    return _save_draft(page, actor, data.get("note") or f"Suppression du bloc {b['type']}", data)


def duplicate_block(page: Page, actor, data) -> dict:
    page = _locked(page)
    i = _index(page, str(data.get("block")))
    copy = {**page.blocks[i], "id": B.new_id()}
    page.blocks.insert(i + 1, copy)
    out = _save_draft(page, actor, data.get("note") or "Duplication d'un bloc", data)
    out["block_id"] = copy["id"]
    return out


def set_blocks(page: Page, actor, data) -> dict:
    """Replace the whole draft (list of blocks)."""
    page = _locked(page)
    raw = data.get("blocks")
    if isinstance(raw, str):
        import json

        raw = json.loads(raw)
    before, page.blocks = page.blocks, B.clean_blocks(raw)
    addons.check_new_blocks(page.site, page.blocks, before)
    return _save_draft(page, actor, data.get("note") or "Remplacement du contenu", data)


def undo(page: Page, actor, data) -> dict:
    """RG03 — back to the previous revision (the undo itself is a new revision)."""
    page = _locked(page)
    prev = PageRevision.objects.filter(page=page, version__lt=page.version).order_by("-version").first()
    require(prev is not None, "RG03", _("Nothing to undo."))
    page.blocks, page.title = prev.blocks, prev.title
    return _save_draft(page, actor, f"Annulation : retour à la version {prev.version}", {})


def restore(page: Page, actor, data) -> dict:
    page = _locked(page)
    rev = PageRevision.objects.filter(page=page, version=int(data.get("version") or 0)).first()
    require(rev is not None, "RG03", _("Unknown version."), "version")
    page.blocks, page.title = rev.blocks, rev.title
    return _save_draft(page, actor, f"Restauration de la version {rev.version}", {})


def outline(page: Page, actor=None, data=None) -> dict:
    """Short view of the draft for the editor and the AI: id, type, title of each block."""
    return {
        "page": page.pk,
        "title": page.title,
        "path": "/" + page.path,
        "version": page.version,
        "status": page.status,
        "changed_since_publish": page.blocks != page.live_blocks,
        "blocks": [
            {
                "id": b["id"],
                "type": b["type"],
                "summary": str(b["data"].get("title") or b["data"].get("text") or b["data"].get("body") or "")[:80],
            }
            for b in page.blocks
        ],
    }


def guard_publish(page: Page, actor, data) -> None:
    require(page.site.archived_at is None, "RG05", _("The site is archived."))


def effect_publish(page: Page, actor, data) -> None:
    page.live_blocks, page.live_title = page.blocks, page.title
    page.published_at = timezone.now()
    page.publish_at = None
    if page.path == "" and page.language == page.site.default_language:
        Site.objects.filter(pk=page.site_id).update(home_page=page)


def guard_schedule(page: Page, actor, data) -> None:
    require(
        bool(page.publish_at) and page.publish_at > timezone.now(),
        "RG06",
        _("Set a future publication date first."),
        "publish_at",
    )


def publish_due(*, now: dt.datetime | None = None) -> int:
    """RG06 — scheduled pages whose time has come (nightly / every 15 min)."""
    n = 0
    for page in Page.objects.filter(status="scheduled", publish_at__lte=now or timezone.now()).select_related("site"):
        effect_publish(page, None, {})
        page.status = Page.Status.PUBLISHED
        page.save()
        emit("website.page.published", payload(page, None, site_id=page.site_id, scheduled=True))
        n += 1
    return n


def duplicate_page(page: Page, actor, data) -> dict:
    base = f"{page.slug or 'accueil'}-copie"
    slug, i = base, 1
    while Page.objects.filter(
        site_id=page.site_id, language=page.language, slug=slug, parent_id=page.parent_id
    ).exists():
        i += 1
        slug = f"{base}{i}"
    copy = Page(
        entity_id=page.entity_id,
        site_id=page.site_id,
        parent_id=page.parent_id,
        title=f"{page.title} (copie)",
        slug=slug,
        language=page.language,
        template=page.template,
        blocks=page.blocks,
        created_by=actor,
        in_menu=False,
    )
    prepare_page(copy)
    copy.save()
    return {"id": copy.pk, "path": copy.path}


def translate_page(page: Page, actor, data) -> dict:
    """Creates the draft of the page in another language (same blocks, to translate)."""
    lang = str(data.get("language") or "").strip()[:5]
    require(bool(lang) and lang != page.language, "RG01", _("Choose another language."), "language")
    copy = Page(
        entity_id=page.entity_id,
        site_id=page.site_id,
        title=page.title,
        slug=page.slug,
        language=lang,
        template=page.template,
        blocks=page.blocks,
        translation_of=page.translation_of or page,
        created_by=actor,
        parent=None,
    )
    prepare_page(copy)
    copy.save()
    return {"id": copy.pk, "language": lang}


# ── Starter site (F01) ───────────────────────────────────────────────────────────────────────

STARTER = {
    "accueil": (
        "Accueil",
        "",
        [
            {
                "type": "hero",
                "data": {
                    "title": "{name}",
                    "subtitle": "{tagline}",
                    "button_label": "Nous contacter",
                    "button_link": "/contact",
                },
            },
            {
                "type": "features",
                "data": {
                    "title": "Ce que nous proposons",
                    "columns": 3,
                    "items": [
                        {"icon": "⭐", "title": "Qualité", "text": "Des prestations soignées."},
                        {"icon": "zap", "title": "Réactivité", "text": "Une réponse rapide à chaque demande."},
                        {"icon": "handshake", "title": "Proximité", "text": "Une équipe à votre écoute."},
                    ],
                },
            },
            {
                "type": "cta",
                "data": {"title": "Parlons de votre projet", "button_label": "Écrivez-nous", "button_link": "/contact"},
            },
        ],
    ),
    "a-propos": (
        "À propos",
        "a-propos",
        [{"type": "text", "data": {"title": "Notre histoire", "body": "Présentez votre organisation ici."}}],
    ),
    "contact": (
        "Contact",
        "contact",
        [
            {"type": "contact", "data": {"title": "Nous trouver", "hours": "Lundi au vendredi, 8 h – 17 h"}},
            {"type": "form", "data": {"title": "Écrivez-nous", "form": "contact"}},
            {"type": "map", "data": {}},
        ],
    ),
}


@transaction.atomic
def create_starter(site: Site, actor=None, data=None) -> dict:
    """F01 — home, about and contact pages, header menu, published at once (idempotent per address)."""
    made = []
    for order, (title, slug, blocks) in enumerate(STARTER.values()):
        if Page.objects.filter(site=site, language=site.default_language, path=slug).exists():
            continue
        # e.g. « form » needs website_forms
        blocks = [b for b in blocks if b["type"] in B.TYPES and addons.block_on(b, site)]
        filled = [
            {
                **b,
                "data": {
                    k: (v.format(name=site.name, tagline=site.tagline or "") if isinstance(v, str) else v)
                    for k, v in b["data"].items()
                },
            }
            for b in blocks
        ]
        page = Page(
            entity_id=site.entity_id,
            site=site,
            title=title,
            slug=slug,
            language=site.default_language,
            blocks=filled,
            order=order,
            created_by=actor,
        )
        prepare_page(page)
        page.save()
        _revision(page, actor=actor, note="Création")
        page.save()
        effect_publish(page, actor, {})
        page.status = Page.Status.PUBLISHED
        page.save()
        MenuItem.objects.get_or_create(
            entity_id=site.entity_id, site=site, location="header", page=page, defaults={"label": title, "order": order}
        )
        made.append(page.pk)
    return {"pages": made}


def set_theme(site: Site, actor, data) -> dict:
    """Change colours/font quickly (site colour override; the theme itself through the Themes list)."""
    if data.get("theme"):
        t = Theme.objects.filter(entity_id=site.entity_id, code=data["theme"]).first()
        require(t is not None, "RG07", _("Unknown theme."), "theme")
        site.theme = t
    if data.get("primary_color"):
        site.primary_color = str(data["primary_color"])
    check_site(site)
    site.save()
    return {"theme": site.theme.code if site.theme else None, "primary_color": site.primary_color}


def block_library(site: Site, actor=None, data=None) -> dict:
    return {"blocks": addons.catalog(site)}


# ── Visits and redirects (RG08) ───────────────────────────────────────────────────────────────


def count_view(site: Site, path: str) -> None:
    if not site.track_visits:
        return
    day = timezone.localdate()
    try:
        with transaction.atomic():
            n = PageView.objects.filter(site=site, path=path[:400], day=day).update(views=F("views") + 1)
            if not n:
                PageView.objects.create(entity_id=site.entity_id, site=site, path=path[:400], day=day, views=1)
    except IntegrityError:
        try:
            PageView.objects.filter(site=site, path=path[:400], day=day).update(views=F("views") + 1)
        except OperationalError:
            pass
    except OperationalError:  # database busy (e.g. SQLite locked): a lost visit never breaks the page
        pass


def find_redirect(site: Site, path: str) -> Redirect | None:
    r = Redirect.objects.filter(
        site=site, source__in=[path, "/" + path.strip("/"), "/" + path.strip("/") + "/"], archived_at__isnull=True
    ).first()
    if r:
        Redirect.objects.filter(pk=r.pk).update(hits=F("hits") + 1)
    return r


def stats(site: Site, actor=None, data=None) -> dict:
    """R02 — views over N days, top pages."""
    days = int((data or {}).get("days") or 30)
    since = timezone.localdate() - dt.timedelta(days=days)
    qs = PageView.objects.filter(site=site, day__gte=since)
    from django.db.models import Sum

    top = list(qs.values("path").annotate(v=Sum("views")).order_by("-v")[:10])
    per_day = list(qs.values("day").annotate(v=Sum("views")).order_by("day"))
    return {
        "total": sum(r["v"] for r in per_day),
        "top": [{"path": r["path"], "views": r["v"]} for r in top],
        "per_day": [{"day": r["day"].isoformat(), "views": r["v"]} for r in per_day],
    }


def check_post(p: Post) -> None:
    p.slug = p.slug or slugify(p.title)[:80]
    require(bool(p.slug), "RG01", _("Give the post a title or an address."), "slug")
    clash = Post.objects.filter(site_id=p.site_id, slug=p.slug).exclude(pk=p.pk)
    require(not clash.exists(), "RG01", _("Another post already has this address."), "slug")
    check_post_tags(p)
    p.blocks = B.clean_blocks(p.blocks or [])
    _check_addons(p.site, p)
    require(B.safe_url(p.cover_url), "RG04", _("Links start with https:// or /."), "cover_url")


def effect_post_publish(p: Post, actor, data) -> None:
    p.published_at = p.published_at or timezone.now()


def check_menu(m: MenuItem) -> None:
    require(bool(m.page_id or m.url), "RG04", _("Choose a page or type a link."), "url")
    require(B.safe_url(m.url), "RG04", _("Links start with https://, / or #."), "url")
    if m.page_id:
        require(m.page.site_id == m.site_id, "RG04", _("The page belongs to another site."), "page")


def check_media(m) -> None:
    require(B.safe_url(m.url) and m.url != "", "RG04", _("Links start with https:// or /."), "url")


def check_redirect(r: Redirect) -> None:
    r.source = "/" + r.source.strip().lstrip("/")
    require(B.safe_url(r.target) and r.target != "", "RG08", _("Target starts with https:// or /."), "target")
    require(r.source != r.target, "RG08", _("A page cannot redirect to itself."), "target")


# ── Interfaces for the add-ons ────────────────────────────────────────────────────────────────


def contact_for(*, entity_id: int, name: str, email: str = "", phone: str = "", actor=None):
    """Find the visitor's contact by email then phone, else create it (add-ons requiring module 9 only)."""
    from modules.contacts.models import Contact

    email, phone, name = (email or "").strip().lower(), (phone or "").strip(), (name or "").strip()[:200]
    require(bool(email or phone), "RG09", _("Give an email or a phone number."), "email")
    qs = Contact.objects.filter(entity_id=entity_id, archived_at__isnull=True)
    c = (qs.filter(email__iexact=email).first() if email else None) or (
        qs.filter(phone=phone).first() if phone else None
    )
    if c is None:
        c = Contact.objects.create(
            entity_id=entity_id, name=name or email or phone, email=email, phone=phone, kind="person"
        )
    return c


def visitor(request, *, required=("name",)) -> dict:
    """Name / email / phone typed in an add-on block, checked."""
    import re as _re

    d = {k: (request.POST.get(k) or "").strip()[:200] for k in ("name", "email", "phone", "notes")}
    for k in required:
        require(
            bool(d.get(k)),
            "RG09",
            _("Please fill in: %(f)s.") % {"f": {"name": "nom", "email": "email", "phone": "téléphone"}.get(k, k)},
            k,
        )
    if d["email"]:
        require(bool(_re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", d["email"])), "RG09", _("Invalid email."), "email")
    return d


ROBOT = "omni.website"


def robot(entity_id: int, *perms: str):
    """Technical account acting for anonymous visitors when a module service checks a right (ticket, payment…):
    visible in the journal, cannot log in, holds only the rights the add-on names."""
    from django.contrib.auth import get_user_model

    from omni.core.models import Grant

    user, created = get_user_model().objects.get_or_create(
        username=ROBOT, defaults={"first_name": "Site", "last_name": "web"}
    )
    if created:
        user.set_unusable_password()
        user.save()
    for perm in perms:
        Grant.objects.get_or_create(user=user, entity_id=entity_id, permission=perm)
    return user


def check_component(c) -> None:
    """RG04 the blocks are valid; a component never contains another component (no loop)."""
    c.code = slugify(c.code or c.name)[:40]
    c.blocks = B.clean_blocks(c.blocks or [])
    _check_addons(c.site, c)
    require(
        all(b.get("type") != "component" for b in c.blocks),
        "RG04",
        _("A component cannot contain another component."),
        "blocks",
    )


def check_post_tags(p) -> None:
    """Post.tags hold codes of the managed tag list: unknown names become new tags (like WordPress)."""
    from .models import PostTag

    codes = []
    for raw in p.tags or []:
        name = str(raw).strip()[:60]
        if not name:
            continue
        code = slugify(name)[:30] or name.lower()[:30]
        PostTag.objects.get_or_create(entity_id=p.entity_id, code=code, defaults={"name": name})
        codes.append(code)
    p.tags = sorted(set(codes))
