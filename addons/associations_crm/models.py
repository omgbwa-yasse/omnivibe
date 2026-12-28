from django.db import models
from django.utils.translation import gettext_lazy as _
from omni.vertical import VModel


class MemberInteraction(VModel):
    member = models.ForeignKey("omni_associations.Member", on_delete=models.CASCADE, related_name="+")
    kind = models.CharField(_("kind"), max_length=30, default="call")
    subject = models.CharField(_("subject"), max_length=200)
    note = models.TextField(_("note"), blank=True)
    outcome = models.CharField(_("outcome"), max_length=30, blank=True)
    next_action_on = models.DateField(_("next action"), null=True, blank=True)
