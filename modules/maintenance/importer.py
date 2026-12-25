"""Import of equipment (module 123): one row = one piece of equipment, type and site given by their code."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db.models import Q
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy as _l

from omni.imports import Column, Importer, choice, normalize, parse_date

from . import permissions as perms
from .models import EquipmentType, Site
from .services.assets import create_equipment

CRITICALITY = {"A": "A", "B": "B", "C": "C", "critique": "A", "important": "B", "normal": "C",
               "critical": "A", "major": "B", "minor": "C"}


def _type(entity_id: int, value: str) -> EquipmentType:
    key = normalize(value)
    for t in EquipmentType.objects.filter(entity_id=entity_id, is_active=True):
        if key in (normalize(t.code), normalize(t.label()), normalize(t.prefix)):
            return t
    raise ValidationError({"type": [_("Unknown equipment type “%(v)s”.") % {"v": value}]})


def _site(entity_id: int, value: str) -> Site:
    site = Site.objects.filter(Q(code__iexact=value.strip()) | Q(name__iexact=value.strip()),
                               entity_id=entity_id, is_active=True).first()
    if site is None:
        raise ValidationError({"site": [_("Unknown site “%(v)s”.") % {"v": value}]})
    return site


def create_row(*, actor, entity_id: int, row: dict, context: dict) -> str:
    fields = {k: row[k].strip() for k in ("manufacturer", "model_ref", "serial_number") if row.get(k, "").strip()}
    if row.get("criticality", "").strip():
        fields["criticality"] = choice(row["criticality"], CRITICALITY, field_name="criticality")
    for k in ("commissioned_on", "warranty_until"):
        if row.get(k, "").strip():
            fields[k] = parse_date(row[k], field_name=k)
    if value := row.get("replacement_value", "").replace(" ", "").replace(",", ".").strip():
        try:
            fields["replacement_value"] = Decimal(value)
        except InvalidOperation as exc:
            raise ValidationError({"replacement_value": [_("Enter a number.")]}) from exc
    eq = create_equipment(actor=actor, entity_id=entity_id, name=row.get("name", "").strip(),
                          type_id=_type(entity_id, row.get("type", "")).pk,
                          site_id=_site(entity_id, row.get("site", "")).pk, **fields)
    return f"{eq.code} {eq.name}"


IMPORTER = Importer(
    code="maintenance_equipment", module="maintenance", label=_l("Equipment"), permission=perms.MANAGE_ASSETS,
    create=create_row,
    help=_l("The equipment code is given by the numbering setting; type and site must already exist."),
    fields=[
        Column("name", _l("Name"), required=True, aliases=("nom", "designation", "libelle")),
        Column("type", _l("Equipment type"), required=True, aliases=("type", "categorie", "famille")),
        Column("site", _l("Site"), required=True, aliases=("site", "batiment", "lieu")),
        Column("criticality", _l("Criticality"), aliases=("criticite",), help=_l("A, B or C.")),
        Column("manufacturer", _l("Manufacturer"), aliases=("fabricant", "marque")),
        Column("model_ref", _l("Model"), aliases=("modele", "reference")),
        Column("serial_number", _l("Serial number"), aliases=("numero de serie", "n de serie", "serie")),
        Column("commissioned_on", _l("Commissioned on"), aliases=("mise en service", "date de mise en service"),
               help=_l("DD/MM/YYYY.")),
        Column("warranty_until", _l("Warranty until"), aliases=("garantie", "fin de garantie"),
               help=_l("DD/MM/YYYY.")),
        Column("replacement_value", _l("Replacement value"), aliases=("valeur", "valeur de remplacement")),
    ],
    example=[{"Nom": "Groupe électrogène 60 kVA", "Type": "GEN", "Site": "SIEGE", "Criticité": "A",
              "Fabricant": "SDMO", "Mise en service": "15/03/2022", "Garantie": "15/03/2027"}],
)
