from __future__ import annotations

from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel


class PartyForumTopic(VModel):
    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        CLOSED = "closed", _("Closed")
        ARCHIVED = "archived", _("Archived")

    association = models.ForeignKey(
        "omni_associations.Association",
        on_delete=models.CASCADE,
        related_name="+",
        verbose_name=_("party"),
    )
    representation = models.ForeignKey(
        "omni_associations_party.PartyRepresentation",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("representation"),
    )
    channel = models.OneToOneField(
        "omni_chat.Channel",
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("chat channel"),
    )
    title = models.CharField(_("title"), max_length=200)
    description = models.TextField(_("description"), blank=True)
    pinned = models.BooleanField(_("pinned"), default=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OPEN)

    class Meta:
        ordering = ["-pinned", "-created_at"]

    def __str__(self) -> str:
        return self.title
