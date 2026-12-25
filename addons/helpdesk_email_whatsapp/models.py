"""A conversation of the inbox and the ticket it opened."""
from django.db import models

from omni.core.models import Entity


class TicketLink(models.Model):
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    conversation = models.OneToOneField("omni_communication.Conversation", on_delete=models.CASCADE, related_name="+")
    ticket = models.OneToOneField("omni_helpdesk.Ticket", on_delete=models.CASCADE, related_name="+")
    last_message_id = models.IntegerField(default=0)
    last_comment_id = models.CharField(max_length=40, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.conversation_id} → {self.ticket_id}"
