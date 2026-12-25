"""Module 140: requests made to the AI by tagging it in a conversation between colleagues (RG09–RG13)."""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import Entity


class MentionJob(models.Model):
    class Status(models.TextChoices):
        QUEUED = "queued", _("Queued")
        RUNNING = "running", _("Running")
        WAITING = "waiting", _("Waiting for the author's confirmation")
        DONE = "done", _("Done")
        REFUSED = "refused", _("Refused")
        FAILED = "failed", _("Failed")

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+",
                               verbose_name=_("asked by"))
    source = models.CharField(_("source"), max_length=20)                 # chat | workplaces | notes
    ref = models.JSONField(_("where"), default=dict)                     # ids needed to read and answer the thread
    label = models.CharField(_("conversation"), max_length=200, blank=True)
    link = models.CharField(_("link"), max_length=300, blank=True)
    request = models.TextField(_("request"))
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.QUEUED)
    conversation = models.ForeignKey("omni_ai_assistant.Conversation", null=True, blank=True,
                                     on_delete=models.SET_NULL, related_name="+")
    private = models.BooleanField(_("answered privately"), default=False)
    reply = models.TextField(_("reply"), blank=True)
    error = models.CharField(_("error"), max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    done_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["entity", "author", "created_at"], name="aig_mention_day")]
        verbose_name = _("AI mention")
        verbose_name_plural = _("AI mentions")

    def __str__(self) -> str:
        return f"@IA {self.label}"
