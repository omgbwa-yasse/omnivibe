from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class MapView(SectorModel):
    """A map of the records of a Studio object that carry a position (latitude and longitude fields)."""

    object = models.ForeignKey("omni_studio.ObjectDefinition", on_delete=models.CASCADE, related_name="+",
                               verbose_name=_("Studio object"))
    name = models.CharField(_("name"), max_length=120)
    lat_field = models.SlugField(_("latitude field"), max_length=50)
    lng_field = models.SlugField(_("longitude field"), max_length=50)
    color_field = models.SlugField(_("colour by"), max_length=50, blank=True, help_text="Champ choix (une couleur par valeur)")
    label_fields = models.JSONField(_("fields in the bubble"), default=list, blank=True)
    filters = models.JSONField(_("filters"), default=dict, blank=True, help_text='{"statut": "ouvert"}')
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("map view")
