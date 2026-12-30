"""Link between a public contract (148) and the register of contracts (19)."""
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel


class ContractLink(VModel):
    source = models.OneToOneField("omni_public_tenders.Contract", on_delete=models.CASCADE, related_name="+",
                                  verbose_name=_("public contract"))
    contract = models.OneToOneField("omni_contracts.Contract", on_delete=models.CASCADE, related_name="+",
                                    verbose_name=_("contract"))
    amendments = models.JSONField(default=list, blank=True, editable=False)      # ids already copied

    class Meta:
        verbose_name = _("public contract in the register")
        verbose_name_plural = _("public contracts in the register")
