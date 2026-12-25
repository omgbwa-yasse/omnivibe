"""Module 79 Adhésions et cotisations: membership categories, members with card numbers, dues per period."""
from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel, money


class MembershipCategory(SectorModel):
    code = models.SlugField(_("code"), max_length=30)
    name = models.CharField(_("name"), max_length=120)
    dues_amount = money(_("dues amount"))
    period_months = models.PositiveIntegerField(_("period (months)"), default=12)
    min_age = models.PositiveIntegerField(_("minimum age"), null=True, blank=True)
    max_age = models.PositiveIntegerField(_("maximum age"), null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="memberships_cat_uniq")]


class Member(SectorModel):
    class State(models.TextChoices):
        PENDING = "pending", _("Pending dues")
        ACTIVE = "active", _("Active")
        LAPSED = "lapsed", _("Lapsed")
        RESIGNED = "resigned", _("Resigned")

    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    category = models.ForeignKey(MembershipCategory, on_delete=models.PROTECT, related_name="members")
    number = models.CharField(_("member number"), max_length=40, blank=True)
    birth_date = models.DateField(_("birth date"), null=True, blank=True)
    joined_on = models.DateField(_("joined on"))
    paid_until = models.DateField(_("dues paid until"), null=True, blank=True)
    state = models.CharField(_("state"), max_length=10, choices=State.choices, default=State.PENDING)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "contact"], name="memberships_member_uniq")]


class Dues(SectorModel):
    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="dues")
    period_start = models.DateField(_("period start"))
    period_end = models.DateField(_("period end"))
    amount = money(_("amount"))
    paid_on = models.DateField(_("paid on"))
    method = models.CharField(_("method"), max_length=20, default="cash")
