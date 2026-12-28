from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel


class PortalAccount(VModel):
    class Status(models.TextChoices):
        INVITED = "invited", _("Invited")
        ACTIVE = "active", _("Active")
        BLOCKED = "blocked", _("Blocked")

    member = models.ForeignKey("omni_associations.Member", on_delete=models.CASCADE, related_name="+")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="association_portal_accounts",
        verbose_name=_("user account"),
    )
    email = models.EmailField(_("email"))
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.INVITED)
    last_login = models.DateTimeField(_("last login"), null=True, blank=True)

    class Meta:
        ordering = ["member"]
        constraints = [models.UniqueConstraint(fields=["member"], name="assoc_portal_member_once")]
