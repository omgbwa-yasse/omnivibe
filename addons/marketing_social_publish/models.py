"""Social networks: the publications of marketing contents and the comments received under them."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from omni.core import secrets
from omni.sector import SectorModel

NETWORKS = [("facebook", _("Facebook")), ("instagram", _("Instagram")), ("linkedin", _("LinkedIn"))]


class SocialAccount(SectorModel):
    """A page connected in one click on a network other than Meta's (those are communication_meta.MetaAccount).
    Never typed in: connect.py creates it after the login of a person who manages the page."""

    PROVIDERS = [("demo", _("Demonstration (sends nothing)")), ("linkedin", _("LinkedIn"))]
    SECRET = ("secrets_enc",)

    network = models.CharField(_("network"), max_length=10, choices=[("linkedin", _("LinkedIn"))], editable=False)
    provider = models.CharField(_("provider"), max_length=10, choices=PROVIDERS, editable=False)
    name = models.CharField(_("name"), max_length=150, editable=False)
    external_id = models.CharField(_("page id"), max_length=60, editable=False)
    secrets_enc = models.TextField(blank=True, editable=False)          # {"access_token", "refresh_token"}, encrypted
    expires_at = models.DateTimeField(_("authorisation until"), null=True, blank=True, editable=False)
    renewable = models.BooleanField(_("renewed by itself"), default=False, editable=False)
    warned_at = models.DateTimeField(null=True, blank=True, editable=False)
    is_active = models.BooleanField(_("active"), default=True, editable=False)

    class Meta:
        ordering = ["name"]
        verbose_name = _("connected account")
        constraints = [models.UniqueConstraint(fields=["entity", "network", "external_id"], name="social_account_once")]

    def __str__(self) -> str:
        return self.name

    def tokens(self) -> dict:
        return secrets.decrypt_json(self.secrets_enc) if self.secrets_enc else {}

    def set_tokens(self, tokens: dict) -> None:
        self.secrets_enc = secrets.encrypt_json(tokens) if tokens else ""


class ThroughAccount(SectorModel):
    """Something of one connected account: a Meta account, or an account of another network."""

    account = models.ForeignKey("omni_communication_meta.MetaAccount", null=True, blank=True, on_delete=models.PROTECT,
                                related_name="+", verbose_name=_("Meta account"))
    social_account = models.ForeignKey(SocialAccount, null=True, blank=True, on_delete=models.PROTECT,
                                       related_name="+", verbose_name=_("connected account"))

    class Meta:
        abstract = True

    @property
    def via(self):
        return self.social_account if self.social_account_id else self.account


def through(acc) -> dict:
    """The field of ThroughAccount that holds this account."""
    return {"social_account" if isinstance(acc, SocialAccount) else "account": acc}


def one_account(name: str) -> models.CheckConstraint:
    return models.CheckConstraint(condition=Q(account__isnull=True) ^ Q(social_account__isnull=True), name=name)


class Publication(ThroughAccount):
    """One marketing content on one network of one account; a content may have several."""

    class State(models.TextChoices):
        SCHEDULED = "scheduled", _("Scheduled")
        PUBLISHED = "published", _("Published")
        FAILED = "failed", _("Failed")
        CANCELLED = "cancelled", _("Cancelled")

    content = models.ForeignKey("omni_marketing.ContentItem", on_delete=models.CASCADE, related_name="+",
                                verbose_name=_("content"))
    network = models.CharField(_("network"), max_length=10, choices=NETWORKS, blank=True,
                               help_text=_("Empty: the channel of the content"))
    scheduled_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
                                     verbose_name=_("scheduled by"))
    attempts = models.PositiveSmallIntegerField(_("attempts"), default=0, editable=False)
    post_id = models.CharField(_("post id"), max_length=80, blank=True, editable=False, db_index=True)
    url = models.URLField(_("link of the post"), max_length=500, blank=True, editable=False)
    published_at = models.DateTimeField(_("published at"), null=True, blank=True, editable=False)
    error = models.CharField(_("error"), max_length=300, blank=True, editable=False)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.SCHEDULED,
                             editable=False)

    class Meta:
        ordering = ["-id"]
        constraints = [models.UniqueConstraint(fields=["content", "account", "network"], name="social_publication_once",
                                               condition=~Q(state="cancelled")),
                       models.UniqueConstraint(fields=["content", "social_account"], name="social_publication_once_acc",
                                               condition=~Q(state="cancelled")),
                       one_account("social_publication_account")]

    def __str__(self) -> str:
        return f"{self.content} — {self.get_network_display()}"


class Comment(ThroughAccount):
    """A comment under a post of a connected account, or our answer to it. Never typed in: it comes from the network."""

    class State(models.TextChoices):
        NEW = "new", _("To handle")
        ANSWERED = "answered", _("Answered")
        CLOSED = "closed", _("Closed")

    LOCKED = ("account", "social_account")

    network = models.CharField(_("network"), max_length=10, choices=NETWORKS, editable=False)
    publication = models.ForeignKey(Publication, null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name="comments", verbose_name=_("publication"), editable=False)
    post_id = models.CharField(_("post id"), max_length=80, blank=True, editable=False)
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.CASCADE, related_name="replies",
                               verbose_name=_("in reply to"), editable=False)
    external_id = models.CharField(_("comment id"), max_length=120, editable=False)
    ours = models.BooleanField(_("written by us"), default=False, editable=False)
    author_name = models.CharField(_("written by"), max_length=150, blank=True, editable=False)
    author_ref = models.CharField(_("author id"), max_length=60, blank=True, editable=False)
    text = models.TextField(_("comment"), blank=True, editable=False)
    posted_at = models.DateTimeField(_("posted at"), default=timezone.now, editable=False)
    hidden = models.BooleanField(_("hidden"), default=False, editable=False)
    assignee = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                 related_name="+", verbose_name=_("assigned to"), editable=False)
    lead = models.ForeignKey("omni_crm.Lead", null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                             verbose_name=_("lead"), editable=False)
    # The state belongs to the thread: it is the same on a comment and on its replies.
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.NEW, editable=False)

    class Meta:
        ordering = ["-posted_at"]
        constraints = [models.UniqueConstraint(fields=["account", "external_id"], name="social_comment_once"),
                       models.UniqueConstraint(fields=["social_account", "external_id"],
                                               name="social_comment_once_acc"),
                       one_account("social_comment_account")]
        indexes = [models.Index(fields=["entity", "state", "posted_at"])]

    def __str__(self) -> str:
        return f"{self.author_name or '?'} : {self.text[:60]}"
