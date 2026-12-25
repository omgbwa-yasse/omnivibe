"""Configuration checks of module 136 (docs/03-configuration.md §3.6)."""

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "historical_archives"


@configuration_check(module=M, code="C01", blocking=True, fix="/apps/historical_archives?r=levels",
                     label=_("Levels of description"), message=_("Keep at least a fonds level (rank 1) active."))
def has_levels(entity_id: int) -> bool:
    from .models import DescriptionLevel
    return DescriptionLevel.objects.filter(entity_id=entity_id, is_active=True, rank=1).exists()


@configuration_check(module=M, code="C02", blocking=True, fix="/apps/historical_archives?r=access-rules",
                     label=_("Access periods"),
                     message=_("Declare the access periods of the archives law (check the country pack)."))
def has_access_rules(entity_id: int) -> bool:
    from .models import AccessRule
    return AccessRule.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=M, code="C03", blocking=True, fix="/apps/historical_archives?r=medium-types",
                     label=_("Carrier types"), message=_("Keep at least one active carrier type."))
def has_media(entity_id: int) -> bool:
    from .models import MediumType
    return MediumType.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=M, code="C04", blocking=False, fix="/apps/historical_archives?r=shelves",
                     label=_("Stores"), message=_("Describe the stores (building, room, shelving) to locate boxes."))
def has_shelves(entity_id: int) -> bool:
    from .models import Shelf
    return Shelf.objects.filter(entity_id=entity_id, is_active=True, length_m__gt=0).exists()


@configuration_check(module=M, code="C05", blocking=False, fix="/apps/historical_archives?r=reader-categories",
                     label=_("Reading room"),
                     message=_("Declare the reader categories before opening the reading room."))
def has_reader_categories(entity_id: int) -> bool:
    from .models import ReaderCategory
    return ReaderCategory.objects.filter(entity_id=entity_id, is_active=True).exists()
