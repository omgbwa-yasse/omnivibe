"""Discovery agents that report the machines of the network; each report is reconciled with the asset register."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Agent(SectorModel):
    name = models.CharField(_("name"), max_length=150, help_text="site, réseau ou serveur qui lance la découverte")
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
                              verbose_name=_("assets recorded in the name of"))
    asset_type = models.ForeignKey("omni_helpdesk.AssetType", on_delete=models.PROTECT, related_name="+",
                                   verbose_name=_("type of the new assets"))
    create_new = models.BooleanField(_("create the machines not yet in the register"), default=True)
    token_hash = models.CharField(max_length=64, editable=False, db_index=True)
    token_hint = models.CharField(_("token (end)"), max_length=8, blank=True, editable=False)
    last_report = models.DateTimeField(_("last report"), null=True, blank=True, editable=False)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        ordering = ["name"]


class Discovery(SectorModel):
    class Result(models.TextChoices):
        UPDATED = "updated", _("Asset updated")
        CREATED = "created", _("Asset created")
        NEW = "new", _("New machine, to add")

    agent = models.ForeignKey(Agent, on_delete=models.CASCADE, related_name="discoveries")
    hostname = models.CharField(_("host name"), max_length=120)
    serial_number = models.CharField(_("serial number"), max_length=120, blank=True)
    mac = models.CharField(_("MAC address"), max_length=40, blank=True)
    ip = models.CharField(_("IP address"), max_length=45, blank=True)
    manufacturer = models.CharField(_("manufacturer"), max_length=120, blank=True)
    model_ref = models.CharField(_("model"), max_length=120, blank=True)
    os = models.CharField(_("operating system"), max_length=120, blank=True)
    software = models.JSONField(_("software found"), default=list, blank=True)
    asset = models.ForeignKey("omni_helpdesk.Asset", null=True, blank=True, on_delete=models.SET_NULL,
                              related_name="+", editable=False)
    changes = models.JSONField(_("changes"), default=dict, blank=True, editable=False)
    unlicensed = models.JSONField(_("software without licence"), default=list, blank=True, editable=False)
    result = models.CharField(_("result"), max_length=8, choices=Result.choices, editable=False)
    seen_at = models.DateTimeField(_("seen at"), auto_now_add=True)

    class Meta:
        ordering = ["-id"]
