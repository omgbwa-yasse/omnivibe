"""Parameters P01–P14 and configuration checks C01–C06 of module 34 (docs/03-configuration.md)."""
from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.utils.translation import gettext_lazy as _

from omni.core import sequences
from omni.core.configuration import configuration_check
from omni.core.settings import resolve

NAME = "recruitment"


def setting(key: str, entity_id: int) -> Any:
    return resolve(NAME, key, entity=entity_id).value


def as_int(key: str, entity_id: int) -> int:
    return int(setting(key, entity_id) or 0)


def as_bool(key: str, entity_id: int) -> bool:
    return bool(setting(key, entity_id))


def as_decimal(key: str, entity_id: int) -> Decimal:
    return Decimal(str(setting(key, entity_id) or 0))


@configuration_check(module=NAME, code="C01", blocking=True, label=_("Pipeline"),
                     message=_("Install the defaults or create a pipeline."), fix="/recruitment/config")
def has_pipeline(entity_id: int) -> bool:
    from .models import PipelineTemplate
    from .services.openings import pipeline_errors
    return any(not pipeline_errors(t) for t in PipelineTemplate.objects.filter(entity_id=entity_id, is_active=True))


@configuration_check(module=NAME, code="C02", blocking=True, label=_("Numbering"),
                     message=_("The number format must contain {SEQ}."), fix="/recruitment/config")
def valid_patterns(entity_id: int) -> bool:
    try:
        for key in ("numbering.requisition_pattern", "numbering.opening_pattern"):
            sequences.validate_pattern(setting(key, entity_id))
    except Exception:  # noqa: BLE001 — any invalid pattern fails the check
        return False
    return True


@configuration_check(module=NAME, code="C03", blocking=True, label=_("Recruiter"),
                     message=_("Give the recruiter position to someone."), fix="/org")
def has_recruiter(entity_id: int) -> bool:
    from .permissions import MANAGE
    from .services.common import holders
    return bool(holders(entity_id, MANAGE))


@configuration_check(module=NAME, code="C04", blocking=False, label=_("Offer approver"),
                     message=_("Nobody can approve an offer above the indicative salary."), fix="/org")
def has_approver(entity_id: int) -> bool:
    from .permissions import APPROVE_OFFER
    from .services.common import holders
    return bool(holders(entity_id, APPROVE_OFFER))


@configuration_check(module=NAME, code="C05", blocking=False, label=_("Templates reviewed"),
                     message=_("Review the message templates."), fix="/recruitment/config")
def templates_reviewed(entity_id: int) -> bool:
    return as_bool("templates.reviewed", entity_id)


@configuration_check(module=NAME, code="C06", blocking=False, label=_("Sources"),
                     message=_("Create at least one source."), fix="/recruitment/config")
def has_source(entity_id: int) -> bool:
    from .models import Source
    return Source.objects.filter(entity_id=entity_id, is_active=True).exists()
