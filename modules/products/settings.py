"""Parameters P01–P02 and configuration checks C01–C02 of module 120."""
from __future__ import annotations

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check
from omni.core.sequences import validate_pattern
from omni.core.settings import get_setting, register_usage

NAME = "products"
SEQUENCE = "products.code"


def code_pattern(entity_id: int) -> str:
    return str(get_setting(NAME, "numbering.pattern", entity=entity_id))


def default_unit_code(entity_id: int) -> str:
    return str(get_setting(NAME, "default_unit", entity=entity_id) or "u")


def _used(entity_id: int) -> bool:
    from .models import Product
    return Product.objects.filter(entity_id=entity_id).exists()


register_usage(NAME, "numbering.pattern", _used)


@configuration_check(module=NAME, code="C01", blocking=True, label=_("At least one active unit of measure"),
                     message=_("Activate at least one unit of measure."), fix="/products/settings")
def has_unit(entity_id: int) -> bool:
    from .models import UnitOfMeasure
    return UnitOfMeasure.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=NAME, code="C02", blocking=True, label=_("Valid code format"),
                     message=_("The automatic code format must contain {SEQ}."), fix="/settings/products")
def pattern_valid(entity_id: int) -> bool:
    try:
        validate_pattern(code_pattern(entity_id))
    except ValueError:
        return False
    return True
