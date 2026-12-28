"""Member cards add-on: one card engine for every module that has members or people — Church (145) members,
Associations (146) members, Memberships / clubs (79) members, and Contacts (9) for company staff and business
cards. Templates (colours, texts, layout), numbered cards with validity, QR code checked by a public URL,
revocation and replacement."""

from __future__ import annotations

import secrets

from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, unique_code


class Source(models.TextChoices):
    CHURCH = "church", _("Church members")
    ASSOCIATIONS = "associations", _("Association members")
    MEMBERSHIPS = "memberships", _("Club / membership members")
    STAFF = "staff", _("Company staff (contacts)")
    BUSINESS = "business", _("Business cards (contacts)")


class CardTemplate(VReference):
    class Layout(models.TextChoices):
        LANDSCAPE = "landscape", _("Credit-card format, landscape (85.6 × 54 mm)")
        PORTRAIT = "portrait", _("Badge, portrait (54 × 85.6 mm)")

    source = models.CharField(_("cards for"), max_length=14, choices=Source.choices)
    layout = models.CharField(_("layout"), max_length=10, choices=Layout.choices, default=Layout.LANDSCAPE)
    header = models.CharField(_("header text"), max_length=120, blank=True,
                              help_text=_("Empty = name of the church, association or company."))
    footer = models.CharField(_("footer text"), max_length=200, blank=True)
    back_text = models.TextField(_("text on the back"), blank=True)
    primary_color = models.CharField(_("main colour"), max_length=7, default="#1d4ed8")
    accent_color = models.CharField(_("accent colour"), max_length=7, default="#f59e0b")
    show_qr = models.BooleanField(_("QR code for checking"), default=True)
    validity_months = models.PositiveIntegerField(_("validity (months, 0 = none)"), default=12)

    class Meta(VReference.Meta):
        constraints = [unique_code("cards_template")]


def _token() -> str:
    return secrets.token_urlsafe(18)


class Card(VModel):
    class Status(models.TextChoices):
        ISSUED = "issued", _("Valid")
        REVOKED = "revoked", _("Revoked")
        REPLACED = "replaced", _("Replaced")

    FINAL = ("revoked", "replaced")
    number = models.CharField(_("card number"), max_length=40, blank=True, editable=False)
    template = models.ForeignKey(CardTemplate, on_delete=models.PROTECT, related_name="cards")
    source = models.CharField(_("source"), max_length=14, choices=Source.choices, editable=False)
    record_ref = models.CharField(_("record (id in the source module)"), max_length=40)
    holder = models.CharField(_("holder"), max_length=200, editable=False)
    title = models.CharField(_("title / category"), max_length=200, blank=True, editable=False)
    organisation = models.CharField(_("organisation"), max_length=200, blank=True, editable=False)
    member_number = models.CharField(_("member number"), max_length=60, blank=True, editable=False)
    details = models.JSONField(_("other lines"), default=list, blank=True, editable=False)
    issued_on = models.DateField(_("issued on"), editable=False)
    valid_until = models.DateField(_("valid until"), null=True, blank=True, editable=False)
    token = models.CharField(max_length=40, default=_token, editable=False, unique=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.ISSUED,
                              editable=False)
    status_reason = models.TextField(_("reason"), blank=True, editable=False)

    class Meta:
        ordering = ["-issued_on", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["template", "record_ref"], condition=Q(status="issued"),
                                    name="cards_one_valid_card"),
        ]

    def __str__(self) -> str:
        return f"{self.number} {self.holder}"
