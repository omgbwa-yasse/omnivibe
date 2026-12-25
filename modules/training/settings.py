"""Parameters P01–P17 and configuration checks C01–C07 of module 129 (docs/03-configuration.md)."""
from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.utils.translation import gettext_lazy as _

from omni.core import sequences
from omni.core.configuration import configuration_check
from omni.core.settings import resolve

NAME = "training"


def setting(key: str, entity_id: int) -> Any:
    return resolve(NAME, key, entity=entity_id).value


def as_int(key: str, entity_id: int) -> int:
    return int(setting(key, entity_id) or 0)


def as_bool(key: str, entity_id: int) -> bool:
    return bool(setting(key, entity_id))


def as_decimal(key: str, entity_id: int) -> Decimal:
    return Decimal(str(setting(key, entity_id) or 0))


@configuration_check(module=NAME, code="C01", blocking=True, label=_("Level scale"),
                     message=_("Install the defaults or create a level scale."), fix="/training/config")
def has_scale(entity_id: int) -> bool:
    from django.db.models import Count

    from .models import SkillScale
    return SkillScale.objects.filter(entity_id=entity_id, is_active=True).annotate(n=Count("levels")).filter(
        n__gte=2).exists()


@configuration_check(module=NAME, code="C02", blocking=True, label=_("Numbering"),
                     message=_("The number format must contain {SEQ}."), fix="/training/config")
def valid_patterns(entity_id: int) -> bool:
    try:
        for key in ("numbering.session_pattern", "numbering.certificate_pattern"):
            sequences.validate_pattern(setting(key, entity_id))
    except Exception:  # noqa: BLE001 — any invalid pattern fails the check
        return False
    return True


@configuration_check(module=NAME, code="C03", blocking=False, label=_("Catalogue"),
                     message=_("The catalogue is empty."), fix="/training/catalog")
def has_course(entity_id: int) -> bool:
    from .models import Course
    return Course.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=NAME, code="C04", blocking=True, label=_("Training officer"),
                     message=_("Give the training officer position to someone."), fix="/org")
def has_officer(entity_id: int) -> bool:
    from .permissions import MANAGE
    from .services.common import holders
    return bool(holders(entity_id, MANAGE))


@configuration_check(module=NAME, code="C05", blocking=False, label=_("Templates reviewed"),
                     message=_("Review the convocation and the certificate."), fix="/training/config")
def templates_reviewed(entity_id: int) -> bool:
    return as_bool("templates.reviewed", entity_id)


@configuration_check(module=NAME, code="C06", blocking=False, label=_("Qualification types confirmed"),
                     message=_("Confirm the validity of the active qualification types."), fix="/training/config")
def qualifications_confirmed(entity_id: int) -> bool:
    from .models import QualificationType
    return not QualificationType.objects.filter(entity_id=entity_id, is_active=True, verify=True).exists()


@configuration_check(module=NAME, code="C07", blocking=False, label=_("Job skill profiles"),
                     message=_("Define the required skills of at least one job."), fix="/training/skills")
def has_profile(entity_id: int) -> bool:
    from .models import JobSkillRequirement
    return JobSkillRequirement.objects.filter(entity_id=entity_id).exists()
