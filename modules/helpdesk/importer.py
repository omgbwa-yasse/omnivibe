"""Import of IT assets (module 123): one row = one asset; the tag comes from the numbering setting."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy as _l

from omni.imports import Column, Importer, normalize, parse_date

from . import permissions as perms
from .models import AssetType
from .services.inventory import create_asset

TEXT = ("serial_number", "manufacturer", "model_ref", "hostname", "os", "location", "notes")


def _type(entity_id: int, value: str) -> AssetType:
    key = normalize(value)
    for t in AssetType.objects.filter(entity_id=entity_id, is_active=True):
        if key in (normalize(t.code), normalize(t.label()), normalize(t.prefix)):
            return t
    raise ValidationError({"type": [_("Unknown asset type “%(v)s”.") % {"v": value}]})


def create_row(*, actor, entity_id: int, row: dict, context: dict) -> str:
    fields: dict = {k: row[k].strip() for k in TEXT if row.get(k, "").strip()}
    for k in ("purchase_date", "warranty_until"):
        if row.get(k, "").strip():
            fields[k] = parse_date(row[k], field_name=k)
    if value := row.get("purchase_cost", "").replace(" ", "").replace(",", ".").strip():
        try:
            fields["purchase_cost"] = Decimal(value)
        except InvalidOperation as exc:
            raise ValidationError({"purchase_cost": [_("Enter a number.")]}) from exc
    a = create_asset(actor=actor, entity_id=entity_id, name=row.get("name", "").strip(),
                     type_id=_type(entity_id, row.get("type", "")).pk, **fields)
    return f"{a.tag} {a.name}"


IMPORTER = Importer(
    code="helpdesk_assets", module="helpdesk", label=_l("IT assets"), permission=perms.MANAGE_ASSETS,
    create=create_row, help=_l("Imported assets are in stock; assign them afterwards."),
    fields=[
        Column("name", _l("Name"), required=True, aliases=("nom", "designation")),
        Column("type", _l("Asset type"), required=True, aliases=("type", "categorie")),
        Column("serial_number", _l("Serial number"), aliases=("numero de serie", "n de serie", "serie")),
        Column("manufacturer", _l("Manufacturer"), aliases=("fabricant", "marque")),
        Column("model_ref", _l("Model"), aliases=("modele",)),
        Column("hostname", _l("Host name"), aliases=("nom d'hote", "nom machine")),
        Column("os", _l("Operating system"), aliases=("systeme", "systeme d'exploitation")),
        Column("purchase_date", _l("Purchase date"), aliases=("date d'achat", "achat"), help=_l("DD/MM/YYYY.")),
        Column("purchase_cost", _l("Purchase cost"), aliases=("cout", "prix", "prix d'achat")),
        Column("warranty_until", _l("Warranty until"), aliases=("garantie", "fin de garantie")),
        Column("location", _l("Location"), aliases=("emplacement", "bureau")),
    ],
    example=[{"Nom": "Portable comptable", "Type": "PC", "Fabricant": "HP", "Modèle": "ProBook 450",
              "N° de série": "5CD1234XYZ", "Date d'achat": "10/01/2026"}],
)
