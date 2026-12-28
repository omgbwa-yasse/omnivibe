from django.db import models
from django.utils.translation import gettext_lazy as _
from omni.vertical import VModel


class MobileRegistration(VModel):
    member = models.ForeignKey("omni_associations.Member", on_delete=models.CASCADE, related_name="+")
    platform = models.CharField(_("platform"), max_length=20)
    push_token = models.CharField(_("push token"), max_length=255, blank=True)
    enabled = models.BooleanField(_("enabled"), default=True)
    last_seen = models.DateTimeField(_("last seen"), null=True, blank=True)

    class Meta:
        ordering = ["member"]
        constraints = [models.UniqueConstraint(fields=["member", "platform"], name="assoc_mobile_member_platform")]
