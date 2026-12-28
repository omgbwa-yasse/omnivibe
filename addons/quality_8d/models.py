"""8D problem solving on a non-conformity of module quality."""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel

STEPS = [("D1", _("Team")), ("D2", _("Problem description")), ("D3", _("Containment")), ("D4", _("Root cause")),
         ("D5", _("Corrective actions chosen")), ("D6", _("Actions implemented")), ("D7", _("Prevention")),
         ("D8", _("Closure and recognition")), ("done", _("Completed"))]


class Report(SectorModel):
    number = models.CharField(_("number"), max_length=30, blank=True, editable=False)
    nonconformity = models.OneToOneField("omni_quality.NonConformity", on_delete=models.PROTECT, related_name="+",
                                         verbose_name=_("non-conformity"))
    leader = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
                               verbose_name=_("team leader"))
    team = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="+", verbose_name=_("team"))
    d2_what = models.TextField(_("what / where / when / how many (IS / IS NOT)"), blank=True)
    d3_containment = models.TextField(_("containment actions"), blank=True)
    d4_root_cause = models.TextField(_("root cause"), blank=True)
    d4_escape_point = models.TextField(_("why it was not detected"), blank=True)
    d7_prevention = models.TextField(_("prevention (similar products, processes, documents)"), blank=True)
    d8_lessons = models.TextField(_("lessons learnt and recognition"), blank=True)
    step = models.CharField(_("step"), max_length=4, choices=STEPS, default="D1", editable=False)
    closed_at = models.DateTimeField(_("closed at"), null=True, blank=True, editable=False)

    class Meta:
        ordering = ["-id"]
