"""Contact: the common third-party object (spec §16, docs/06-classes.md).

Other modules reference or extend it; they never copy it. Writes go through `services.contact`.
"""
from __future__ import annotations

import re
import unicodedata

from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from omni.core.models import OmniModel


def normalize_name(value: str) -> str:
    """'Ministère  des Finances.' → 'ministere des finances' (duplicate detection)."""
    text = unicodedata.normalize("NFKD", value or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def phone_digits(value: str) -> str:
    return re.sub(r"\D", "", value or "")


class Contact(OmniModel):
    class Kind(models.TextChoices):
        PERSON = "person", _("Person")
        COMPANY = "company", _("Organization")

    class State(models.TextChoices):
        ACTIVE = "active", _("Active")
        ARCHIVED = "archived", _("Archived")
        MERGED = "merged", _("Merged")

    kind = models.CharField(_("type"), max_length=10, choices=Kind.choices, default=Kind.PERSON)
    name = models.CharField(_("name"), max_length=200)
    normalized_name = models.CharField(max_length=200, editable=False, db_index=False)
    company = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="members",
                                verbose_name=_("organization"))
    job_title = models.CharField(_("job title"), max_length=120, blank=True)
    email = models.EmailField(_("email"), blank=True)
    phone = models.CharField(_("phone"), max_length=40, blank=True)
    phone_digits = models.CharField(max_length=40, blank=True, editable=False)
    address = models.CharField(_("address"), max_length=255, blank=True)
    city = models.CharField(_("city"), max_length=120, blank=True)
    country = models.CharField(_("country"), max_length=2, blank=True, help_text="ISO 3166-1 alpha-2")
    tags = models.JSONField(_("tags"), default=list, blank=True)
    notes = models.TextField(_("notes"), blank=True)
    archived_at = models.DateTimeField(_("archived at"), null=True, blank=True, editable=False)
    merged_into = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="absorbed",
                                    editable=False, verbose_name=_("merged into"))

    PERSONAL_FIELDS = ("email", "phone", "address", "notes")

    class Meta:
        verbose_name = _("contact")
        verbose_name_plural = _("contacts")
        ordering = ["name"]
        constraints = [
            models.CheckConstraint(condition=Q(merged_into__isnull=True) | Q(archived_at__isnull=False),
                                   name="contact_merged_is_archived"),
            models.CheckConstraint(condition=Q(kind="person") | Q(company__isnull=True),
                                   name="contact_only_person_has_company"),
        ]
        indexes = [
            models.Index(fields=["entity", "normalized_name"]),
            models.Index(fields=["entity", "phone_digits"]),
            models.Index(fields=["entity", "email"]),
            models.Index(fields=["entity", "archived_at"]),
        ]

    def __str__(self) -> str:
        return self.name

    @property
    def state(self) -> str:
        if self.merged_into_id:
            return self.State.MERGED
        return self.State.ARCHIVED if self.archived_at else self.State.ACTIVE

    @property
    def is_active(self) -> bool:
        return self.archived_at is None

    def refresh_search_keys(self) -> None:
        self.normalized_name = normalize_name(self.name)
        self.phone_digits = phone_digits(self.phone)
