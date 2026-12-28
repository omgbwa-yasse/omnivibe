from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class Exposure(SectorModel):
    """A Studio object shown to the client portal: each contact sees the records linked to them."""

    object = models.ForeignKey("omni_studio.ObjectDefinition", on_delete=models.CASCADE, related_name="+",
                               verbose_name=_("Studio object"))
    title = models.CharField(_("title on the portal"), max_length=120)
    contact_field = models.SlugField(_("contact field"), max_length=50,
                                     help_text="Champ lien vers le contact (omni_contacts.contact) ou champ e-mail")
    shown_fields = models.JSONField(_("fields shown"), default=list, blank=True,
                                    help_text='["statut", "montant"] ; vide = champs de la liste')
    status_field = models.SlugField(_("status field"), max_length=50, blank=True)
    allow_create = models.BooleanField(_("requests from the portal"), default=False)
    subject_field = models.SlugField(_("subject field"), max_length=50, blank=True)
    details_field = models.SlugField(_("details field"), max_length=50, blank=True)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        ordering = ["title"]
        verbose_name = _("portal exposure")
