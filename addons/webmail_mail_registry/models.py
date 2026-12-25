"""Own table of the add-on: which received e-mail (138) became which incoming mail of the registry (116)."""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.core.models import Entity


class RegisteredEmail(models.Model):
    entity = models.ForeignKey(Entity, on_delete=models.PROTECT, related_name="+")
    message = models.ForeignKey("omni_webmail.EmailMessage", on_delete=models.CASCADE, related_name="+",
                                verbose_name=_("e-mail"))
    mail_id = models.CharField(_("mail of module 116"), max_length=64)
    mail_number = models.CharField(_("registry number"), max_length=60, blank=True)
    registered_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL,
                                      related_name="+")
    registered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["message"], name="wmr_registered_once")]

    def __str__(self) -> str:
        return f"{self.message_id} → {self.mail_number}"
