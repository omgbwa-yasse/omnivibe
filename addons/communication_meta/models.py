"""Connected Meta accounts (a WhatsApp Business number, or a Facebook page with its Instagram account), the approved
WhatsApp templates and the delivery state of every message sent through Meta."""
from __future__ import annotations

import secrets as pysecrets

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core import secrets
from omni.core.models import Entity


def _key() -> str:
    return pysecrets.token_urlsafe(24)


class MetaAccount(models.Model):
    KINDS = [("whatsapp", _("WhatsApp Business")), ("page", _("Facebook page and Instagram"))]
    PROVIDERS = [("demo", _("Demonstration (sends nothing)")), ("meta", _("Meta Graph API"))]

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    kind = models.CharField(_("kind"), max_length=10, choices=KINDS)
    name = models.CharField(_("name"), max_length=120)
    provider = models.CharField(_("provider"), max_length=10, choices=PROVIDERS, default="demo")
    phone_number_id = models.CharField(_("phone number id"), max_length=40, blank=True)
    waba_id = models.CharField(_("WhatsApp Business account id"), max_length=40, blank=True)
    display_phone = models.CharField(_("number"), max_length=30, blank=True)
    page_id = models.CharField(_("page id"), max_length=40, blank=True)
    instagram_id = models.CharField(_("Instagram account id"), max_length=40, blank=True)
    channel = models.ForeignKey("omni_communication.InboxChannel", on_delete=models.PROTECT, related_name="+",
                                verbose_name=_("channel"))
    instagram_channel = models.ForeignKey("omni_communication.InboxChannel", null=True, blank=True,
                                          on_delete=models.PROTECT, related_name="+",
                                          verbose_name=_("Instagram channel"))
    secrets_enc = models.TextField(blank=True, editable=False)          # {"access_token", "app_secret"}, encrypted
    key = models.CharField(max_length=40, unique=True, default=_key, editable=False)
    verify_token = models.CharField(max_length=40, default=_key, editable=False)
    # Connected by the login of the Omni application (oauth.py): the page is proven, its identifiers are locked.
    via_app = models.BooleanField(_("connected in one click"), default=False, editable=False)
    verified_at = models.DateTimeField(_("webhook verified at"), null=True, blank=True)
    last_event_at = models.DateTimeField(_("last event"), null=True, blank=True)
    tested_at = models.DateTimeField(_("tested at"), null=True, blank=True)
    test_ok = models.BooleanField(_("connection works"), default=False)
    test_error = models.CharField(_("error"), max_length=300, blank=True)
    templates_synced_at = models.DateTimeField(_("templates synced at"), null=True, blank=True)
    is_active = models.BooleanField(_("active"), default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("Meta account")

    def __str__(self) -> str:
        return self.name

    # secrets never leave the server: read them here, write them with set_secrets
    def secret(self, name: str) -> str:
        return str(secrets.decrypt_json(self.secrets_enc).get(name, ""))

    def has_secret(self, name: str) -> bool:
        return bool(self.secret(name))

    def set_secrets(self, **values: str) -> None:
        data = secrets.decrypt_json(self.secrets_enc)
        data.update({k: v for k, v in values.items() if v})
        self.secrets_enc = secrets.encrypt_json(data)


class MetaTemplate(models.Model):
    account = models.ForeignKey(MetaAccount, on_delete=models.CASCADE, related_name="templates")
    name = models.CharField(_("name"), max_length=120)
    language = models.CharField(_("language"), max_length=12)
    category = models.CharField(_("category"), max_length=20, blank=True)
    status = models.CharField(_("status"), max_length=20)
    body = models.TextField(_("text"), blank=True)
    params = models.PositiveSmallIntegerField(_("variables"), default=0)
    synced_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name", "language"]
        constraints = [models.UniqueConstraint(fields=["account", "name", "language"], name="meta_template_once")]

    def __str__(self) -> str:
        return f"{self.name} ({self.language})"


class MetaMessage(models.Model):
    """Delivery state of a message sent through Meta (statuses of the webhook)."""
    STATUSES = [("sent", _("sent")), ("delivered", _("delivered")), ("read", _("read")), ("failed", _("failed"))]
    RANK = {"sent": 1, "delivered": 2, "read": 3}

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    account = models.ForeignKey(MetaAccount, on_delete=models.CASCADE, related_name="messages")
    message = models.OneToOneField("omni_communication.Message", on_delete=models.CASCADE, related_name="meta")
    external_id = models.CharField(max_length=160, db_index=True)
    status = models.CharField(max_length=10, choices=STATUSES, default="sent")
    error = models.CharField(max_length=300, blank=True)
    template = models.CharField(max_length=120, blank=True)
    status_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.external_id} {self.status}"
