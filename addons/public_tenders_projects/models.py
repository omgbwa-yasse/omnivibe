"""Link between a public contract (148) and the project that carries it out (11)."""
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel


class ProjectLink(VModel):
    contract = models.OneToOneField("omni_public_tenders.Contract", on_delete=models.CASCADE, related_name="+",
                                    verbose_name=_("public contract"))
    project = models.OneToOneField("omni_projects.Project", on_delete=models.CASCADE, related_name="+",
                                   verbose_name=_("project"))

    class Meta:
        verbose_name = _("project of a public contract")
        verbose_name_plural = _("projects of the public contracts")
