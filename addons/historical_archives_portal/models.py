"""Portal of the historical archives (add-on of module 136): online reader accounts, online requests,
portal pages, news, featured units and the search log (docs/01-cadrage.md)."""

from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel

HA = "omni_historical_archives"


class PortalAccount(VModel):
    """Online reader account, distinct from the ERP users. Active only after the first visit (identity checked),
    which creates the reader card of module 136."""

    class Status(models.TextChoices):
        PENDING = "pending", _("Awaiting validation")
        VALIDATED = "validated", _("Validated online (first visit expected)")
        ACTIVE = "active", _("Active")
        REJECTED = "rejected", _("Rejected")
        CLOSED = "closed", _("Closed")

    FINAL = ("rejected", "closed")
    email = models.EmailField(_("email"))
    full_name = models.CharField(_("full name"), max_length=150)
    phone = models.CharField(_("phone"), max_length=40, blank=True)
    category = models.ForeignKey(f"{HA}.ReaderCategory", on_delete=models.PROTECT, related_name="+",
                                 verbose_name=_("category"))
    research_topic = models.CharField(_("research topic"), max_length=255, blank=True)
    rules_accepted = models.BooleanField(_("reading room rules accepted"), default=False)
    password_hash = models.CharField(max_length=128, editable=False)
    reader = models.ForeignKey(f"{HA}.Reader", null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                               editable=False, verbose_name=_("reader card"))
    id_document = models.CharField(_("identity document checked"), max_length=100, blank=True)
    token = models.CharField(max_length=64, blank=True, editable=False, db_index=True)
    token_expires = models.DateTimeField(null=True, blank=True, editable=False)
    last_login = models.DateTimeField(_("last login"), null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=9, choices=Status.choices, default=Status.PENDING,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "email"], name="hap_account_email")]
        ordering = ["-id"]

    def __str__(self) -> str:
        return self.full_name


class PortalRequest(VModel):
    """Request made online: consultation for a visit date, derogation, or reproduction. Accepting it creates the
    reading request or the reproduction order of module 136 (same rules as the reading room)."""

    class Kind(models.TextChoices):
        READING = "reading", _("Consultation in the reading room")
        DEROGATION = "derogation", _("Consultation by derogation")
        REPRODUCTION = "reproduction", _("Reproduction")

    class Status(models.TextChoices):
        SUBMITTED = "submitted", _("Submitted")
        ACCEPTED = "accepted", _("Accepted")
        REFUSED = "refused", _("Refused")
        CANCELLED = "cancelled", _("Cancelled by the reader")

    FINAL = ("accepted", "refused", "cancelled")
    account = models.ForeignKey(PortalAccount, on_delete=models.PROTECT, related_name="requests",
                                verbose_name=_("account"))
    kind = models.CharField(_("kind"), max_length=12, choices=Kind.choices, default=Kind.READING)
    unit = models.ForeignKey(f"{HA}.DescriptionUnit", on_delete=models.PROTECT, related_name="+",
                             verbose_name=_("unit"))
    wanted_on = models.DateField(_("visit date"), null=True, blank=True)
    reason = models.TextField(_("reason given by the reader"), blank=True)
    reproduction_type = models.ForeignKey(f"{HA}.ReproductionType", null=True, blank=True,
                                          on_delete=models.PROTECT, related_name="+", verbose_name=_("reproduction"))
    pages = models.PositiveIntegerField(_("pages / views"), default=1)
    reading_request = models.ForeignKey(f"{HA}.ReadingRequest", null=True, blank=True, on_delete=models.PROTECT,
                                        related_name="+", editable=False, verbose_name=_("communication"))
    reproduction = models.ForeignKey(f"{HA}.ReproductionOrder", null=True, blank=True, on_delete=models.PROTECT,
                                     related_name="+", editable=False, verbose_name=_("reproduction order"))
    status = models.CharField(_("status"), max_length=9, choices=Status.choices, default=Status.SUBMITTED,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        ordering = ["-id"]


class PortalPage(VModel):
    """Editorial page of the portal: access conditions, opening hours, guide to the fonds…"""

    slug = models.SlugField(_("address"), max_length=60)
    title = models.CharField(_("title"), max_length=200)
    body = models.TextField(_("text"), blank=True)
    order = models.PositiveIntegerField(_("order"), default=0)
    published = models.BooleanField(_("published"), default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "slug"], name="hap_page_slug")]
        ordering = ["order", "title"]

    def __str__(self) -> str:
        return self.title


class NewsItem(VModel):
    title = models.CharField(_("title"), max_length=200)
    body = models.TextField(_("text"), blank=True)
    published_on = models.DateField(_("published on"))
    published = models.BooleanField(_("published"), default=True)

    class Meta:
        ordering = ["-published_on"]

    def __str__(self) -> str:
        return self.title


class FeaturedUnit(VModel):
    unit = models.ForeignKey(f"{HA}.DescriptionUnit", on_delete=models.CASCADE, related_name="+",
                             verbose_name=_("unit"))
    caption = models.CharField(_("caption"), max_length=255, blank=True)
    order = models.PositiveIntegerField(_("order"), default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "unit"], name="hap_featured_unit")]
        ordering = ["order"]


class SearchLog(models.Model):
    """Anonymous search log (no IP, no account): terms and number of results, to improve indexing."""

    entity = models.ForeignKey("omni_core.Entity", on_delete=models.CASCADE, related_name="+")
    query = models.CharField(_("terms"), max_length=200)
    filters = models.JSONField(_("filters"), default=dict, blank=True)
    results = models.PositiveIntegerField(_("results"))
    searched_at = models.DateTimeField(_("searched at"), auto_now_add=True)

    class Meta:
        ordering = ["-searched_at"]

    def __str__(self) -> str:
        return self.query
