from django.db import models
from django.utils.translation import gettext_lazy as _

from omni.sector import SectorModel


class HtmlTemplate(SectorModel):
    """A document written in HTML and CSS. With a template code of a module, it replaces its built-in rendering."""

    class PageSize(models.TextChoices):
        A4 = "A4", "A4"
        A5 = "A5", "A5"
        LETTER = "Letter", "Letter"

    class Orientation(models.TextChoices):
        PORTRAIT = "portrait", _("Portrait")
        LANDSCAPE = "landscape", _("Landscape")

    name = models.CharField(_("name"), max_length=120)
    code = models.SlugField(_("template code"), max_length=60, blank=True,
                            help_text="Code du modèle remplacé (ex. invoice) ; vide = document libre.")
    html = models.TextField(_("HTML"), help_text="Champs de fusion {{ champ }} comme dans les modèles.")
    css = models.TextField(_("CSS"), blank=True)
    header_html = models.TextField(_("header"), blank=True, help_text="Répété en haut de chaque page.")
    footer_html = models.TextField(_("footer"), blank=True, help_text="Répété en bas de chaque page.")
    page_size = models.CharField(_("page size"), max_length=8, choices=PageSize.choices, default=PageSize.A4)
    orientation = models.CharField(_("orientation"), max_length=10, choices=Orientation.choices,
                                   default=Orientation.PORTRAIT)
    margin_mm = models.PositiveSmallIntegerField(_("margin (mm)"), default=15)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("HTML template")
        verbose_name_plural = _("HTML templates")
