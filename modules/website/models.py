"""Module 130 Site web (CMS par blocs, type WordPress): sites, thèmes, pages faites de blocs avec brouillon et
version en ligne, révisions, menus, blog, médiathèque, redirections et statistiques de visite.

A page keeps two layers: `blocks` (the draft, edited by people and by the AI editor) and `live_blocks` (what
visitors see), copied on publish. Every edit of the draft writes a `PageRevision` (undo / restore)."""

from __future__ import annotations

import secrets

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, unique_code


def _slug() -> str:
    return secrets.token_urlsafe(6).lower().replace("_", "").replace("-", "")[:8]


class Theme(VReference):
    """Thème : couleurs, police, arrondis et CSS complémentaire (filtré)."""

    primary_color = models.CharField(_("primary colour"), max_length=7, default="#2563eb")
    secondary_color = models.CharField(_("secondary colour"), max_length=7, default="#0f172a")
    background_color = models.CharField(_("background"), max_length=7, default="#ffffff")
    text_color = models.CharField(_("text colour"), max_length=7, default="#0f172a")
    font = models.CharField(
        _("font"),
        max_length=60,
        default="system-ui",
        choices=[
            ("system-ui", "Système"),
            ("serif", "Serif"),
            ("Georgia", "Georgia"),
            ("Verdana", "Verdana"),
            ("monospace", "Monospace"),
        ],
    )
    radius = models.PositiveSmallIntegerField(_("corner radius (px)"), default=8)
    custom_css = models.TextField(_("additional CSS"), blank=True)
    # design tokens (modules/website/design.py TOKENS): hero layout, cards, bands, buttons, type scale…
    # named « design », not « tokens »: the AI console hides every field whose name looks like a secret
    design = models.JSONField(_("design tokens"), default=dict, blank=True)

    class Meta(VReference.Meta):
        constraints = [unique_code("website_theme")]


class Site(VModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Under construction")
        ONLINE = "online", _("Online")
        OFFLINE = "offline", _("Offline (maintenance)")

    LOCKED = ("home_page", "home_page_id")

    code = models.SlugField(_("code"), max_length=40)
    name = models.CharField(_("name"), max_length=150)
    slug = models.SlugField(
        _("public address"), max_length=40, unique=True, default=_slug, help_text=_("Public address: /s/<address>/")
    )
    domain = models.CharField(_("own domain"), max_length=200, blank=True, help_text="www.exemple.cm")
    tagline = models.CharField(_("tagline"), max_length=200, blank=True)
    logo_url = models.CharField(_("logo"), max_length=500, blank=True)
    favicon_url = models.CharField(_("favicon"), max_length=500, blank=True)
    theme = models.ForeignKey(
        Theme, null=True, blank=True, on_delete=models.PROTECT, related_name="sites", verbose_name=_("theme")
    )
    primary_color = models.CharField(_("primary colour (overrides the theme)"), max_length=7, blank=True)
    default_language = models.CharField(_("default language"), max_length=5, default="fr")
    languages = models.JSONField(_("languages"), default=list, blank=True, help_text='["fr", "en"]')
    footer_text = models.CharField(_("footer text"), max_length=500, blank=True)
    social = models.JSONField(
        _("social networks"), default=dict, blank=True, help_text='{"facebook": "https://…", "whatsapp": "+237…"}'
    )
    contact_email = models.EmailField(_("contact email"), blank=True)
    contact_phone = models.CharField(_("contact phone"), max_length=40, blank=True)
    address = models.CharField(_("address"), max_length=255, blank=True)
    seo_title = models.CharField(_("search-engine title"), max_length=70, blank=True)
    seo_description = models.CharField(_("search-engine description"), max_length=160, blank=True)
    maintenance_message = models.CharField(
        _("maintenance message"), max_length=300, default="Le site est en cours de maintenance. Revenez bientôt."
    )
    track_visits = models.BooleanField(_("count visits"), default=True)
    analytics_url = models.CharField(
        _("Matomo / Piwik address"), max_length=300, blank=True, help_text="https://stats.exemple.cm"
    )
    analytics_site_id = models.CharField(_("Matomo site id"), max_length=10, blank=True)
    home_page = models.ForeignKey(
        "Page",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        verbose_name=_("home page"),
        editable=False,
    )
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT)
    status_reason = models.CharField(_("reason"), max_length=255, blank=True)
    published_at = models.DateTimeField(_("online since"), null=True, blank=True, editable=False)
    # Add-ons switched on for this site (addons.py); null: never configured, every add-on of the entity.
    enabled_addons = models.JSONField(_("enabled add-ons"), null=True, blank=True, editable=False)

    class Meta:
        ordering = ["name"]
        constraints = [unique_code("website_site")]

    def __str__(self) -> str:
        return self.name


class Page(VModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        PUBLISHED = "published", _("Published")
        SCHEDULED = "scheduled", _("Scheduled")
        ARCHIVED = "archived", _("Offline")

    LOCKED = ("live_blocks", "version", "path", "live_title")

    site = models.ForeignKey(Site, on_delete=models.CASCADE, related_name="pages", verbose_name=_("site"))
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="children", verbose_name=_("parent page")
    )
    title = models.CharField(_("title"), max_length=200)
    slug = models.SlugField(_("address"), max_length=80, blank=True, help_text=_("Empty = home page"))
    path = models.CharField(_("path"), max_length=400, blank=True, editable=False)
    language = models.CharField(_("language"), max_length=5, default="fr")
    translation_of = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="translations",
        verbose_name=_("translation of"),
    )
    template = models.CharField(
        _("layout"),
        max_length=10,
        default="default",
        choices=[("default", _("With header and footer")), ("landing", _("Landing page")), ("blank", _("Blank"))],
    )
    blocks = models.JSONField(_("blocks (draft)"), default=list, blank=True)
    live_blocks = models.JSONField(_("blocks (online)"), default=list, blank=True, editable=False)
    live_title = models.CharField(max_length=200, blank=True, editable=False)
    seo_title = models.CharField(_("search-engine title"), max_length=70, blank=True)
    seo_description = models.CharField(_("search-engine description"), max_length=160, blank=True)
    og_image = models.CharField(_("sharing image"), max_length=500, blank=True)
    noindex = models.BooleanField(_("hide from search engines"), default=False)
    in_menu = models.BooleanField(_("show in the menu"), default=True)
    order = models.PositiveIntegerField(_("order"), default=0)
    publish_at = models.DateTimeField(_("publish at"), null=True, blank=True)
    version = models.PositiveIntegerField(_("version"), default=0, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT)
    status_reason = models.CharField(_("reason"), max_length=255, blank=True)
    published_at = models.DateTimeField(_("published at"), null=True, blank=True, editable=False)

    class Meta:
        ordering = ["site", "order", "title"]
        constraints = [models.UniqueConstraint(fields=["site", "language", "path"], name="website_page_path")]

    def __str__(self) -> str:
        return self.title


class PageRevision(VModel):
    page = models.ForeignKey(Page, on_delete=models.CASCADE, related_name="revisions", verbose_name=_("page"))
    version = models.PositiveIntegerField(_("version"))
    title = models.CharField(_("title"), max_length=200)
    blocks = models.JSONField(_("blocks"), default=list)
    note = models.CharField(_("change"), max_length=300, blank=True)
    by_ai = models.BooleanField(_("made by the AI editor"), default=False)

    class Meta:
        ordering = ["-version"]
        constraints = [models.UniqueConstraint(fields=["page", "version"], name="website_revision_version")]


class MenuItem(VModel):
    site = models.ForeignKey(Site, on_delete=models.CASCADE, related_name="menu_items", verbose_name=_("site"))
    location = models.CharField(
        _("location"), max_length=10, default="header", choices=[("header", _("Header")), ("footer", _("Footer"))]
    )
    label = models.CharField(_("label"), max_length=80)
    page = models.ForeignKey(
        Page, null=True, blank=True, on_delete=models.CASCADE, related_name="+", verbose_name=_("page")
    )
    url = models.CharField(_("or link"), max_length=500, blank=True)
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.CASCADE, related_name="children", verbose_name=_("parent")
    )
    order = models.PositiveIntegerField(_("order"), default=0)
    new_tab = models.BooleanField(_("open in a new tab"), default=False)
    language = models.CharField(_("language"), max_length=5, blank=True, help_text=_("Empty = every language"))

    class Meta:
        ordering = ["site", "location", "order"]


class PostCategory(VReference):
    class Meta(VReference.Meta):
        constraints = [unique_code("website_post_category")]


class Post(VModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        PUBLISHED = "published", _("Published")
        ARCHIVED = "archived", _("Offline")

    site = models.ForeignKey(Site, on_delete=models.CASCADE, related_name="posts", verbose_name=_("site"))
    title = models.CharField(_("title"), max_length=200)
    slug = models.SlugField(_("address"), max_length=80)
    excerpt = models.CharField(_("summary"), max_length=300, blank=True)
    cover_url = models.CharField(_("cover image"), max_length=500, blank=True)
    blocks = models.JSONField(_("content (blocks)"), default=list, blank=True)
    category = models.ForeignKey(
        PostCategory, null=True, blank=True, on_delete=models.PROTECT, related_name="posts", verbose_name=_("category")
    )
    tags = models.JSONField(_("tags"), default=list, blank=True)
    author_name = models.CharField(_("author"), max_length=120, blank=True)
    language = models.CharField(_("language"), max_length=5, default="fr")
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DRAFT)
    status_reason = models.CharField(_("reason"), max_length=255, blank=True)
    published_at = models.DateTimeField(_("published at"), null=True, blank=True)

    class Meta:
        ordering = ["-published_at", "-id"]
        constraints = [models.UniqueConstraint(fields=["site", "slug"], name="website_post_slug")]

    def __str__(self) -> str:
        return self.title


class MediaAsset(VModel):
    site = models.ForeignKey(
        Site, null=True, blank=True, on_delete=models.CASCADE, related_name="media", verbose_name=_("site")
    )
    name = models.CharField(_("name"), max_length=200)
    url = models.CharField(_("address"), max_length=500)
    alt = models.CharField(_("text alternative"), max_length=200, blank=True)
    kind = models.CharField(
        _("kind"),
        max_length=10,
        default="image",
        choices=[("image", _("Image")), ("video", _("Video")), ("document", _("Document"))],
    )
    tags = models.JSONField(_("tags"), default=list, blank=True)

    def __str__(self) -> str:
        return self.name


class Redirect(VModel):
    LOCKED = ("hits",)

    site = models.ForeignKey(Site, on_delete=models.CASCADE, related_name="redirects", verbose_name=_("site"))
    source = models.CharField(_("old address"), max_length=400, help_text="/ancienne-page")
    target = models.CharField(_("new address"), max_length=500)
    permanent = models.BooleanField(_("permanent (301)"), default=True)
    hits = models.PositiveIntegerField(_("uses"), default=0, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["site", "source"], name="website_redirect_source")]


class PageView(VModel):
    """Daily visit counter per path (no cookie, no personal data)."""

    site = models.ForeignKey(Site, on_delete=models.CASCADE, related_name="views", verbose_name=_("site"))
    path = models.CharField(_("path"), max_length=400)
    day = models.DateField(_("day"))
    views = models.PositiveIntegerField(_("views"), default=0)

    class Meta:
        ordering = ["-day", "-views"]
        constraints = [models.UniqueConstraint(fields=["site", "path", "day"], name="website_view_day")]


class PostTag(VReference):
    """Étiquette d'article : liste gérée (code = valeur stockée dans Post.tags),
    nuage d'étiquettes et filtre du blog."""

    class Meta(VReference.Meta):
        constraints = [unique_code("website_post_tag")]


class Component(VModel):
    """Composant réutilisable : une suite de blocs enregistrée une fois (bandeau promo, pied de page, appel à
    l'action) et posée sur plusieurs pages par le bloc « component » ; le modifier change toutes les pages."""

    site = models.ForeignKey(Site, on_delete=models.CASCADE, related_name="components", verbose_name=_("site"))
    code = models.SlugField(_("code"), max_length=40)
    name = models.CharField(_("name"), max_length=120)
    description = models.CharField(_("description"), max_length=300, blank=True)
    blocks = models.JSONField(_("content (blocks)"), default=list, blank=True)

    class Meta:
        ordering = ["site", "name"]
        constraints = [models.UniqueConstraint(fields=["site", "code"], name="website_component_code")]

    def __str__(self) -> str:
        return self.name
