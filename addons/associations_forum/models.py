from django.db import models
from django.utils.translation import gettext_lazy as _
from omni.vertical import VModel


class ForumTopic(VModel):
    association = models.ForeignKey("omni_associations.Association", on_delete=models.CASCADE, related_name="+")
    section = models.ForeignKey("omni_associations.Section", null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    title = models.CharField(_("title"), max_length=200)
    body = models.TextField(_("message"), blank=True)
    pinned = models.BooleanField(_("pinned"), default=False)
    status = models.CharField(_("status"), max_length=10, default="open")

    class Meta:
        ordering = ["-pinned", "-created_at"]


class ForumMessage(VModel):
    """Reply of a member to a topic; a manager archives it to take it off the discussion."""

    topic = models.ForeignKey(ForumTopic, on_delete=models.CASCADE, related_name="messages", verbose_name=_("topic"))
    member = models.ForeignKey("omni_associations.Member", on_delete=models.PROTECT, related_name="+",
                               verbose_name=_("member"))
    body = models.TextField(_("message"))

    class Meta:
        ordering = ["created_at", "pk"]
