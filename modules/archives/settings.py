"""Parameters and configuration checks of module 14 (docs/03-configuration.md).

The checks reuse the archives checklist (selectors.checklist), which stays the public interface
for the add-ons that require "archives configured".
"""
from __future__ import annotations

from django.conf import settings as django_settings
from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check
from omni.core.models import Entity
from omni.core.settings import get_setting

NAME = "archives"


def max_upload_mb(entity: Entity | int | None) -> int:
    """P01 — size limit of one file; never above the server limit OMNI_MAX_UPLOAD_MB."""
    server = int(django_settings.OMNI_MAX_UPLOAD_MB)
    if entity is None:
        return server
    return min(int(get_setting(NAME, "upload.max_mb", entity=entity)), server)


def _check(name: str):
    def test(entity_id: int) -> bool:
        from .selectors import checklist
        return bool(getattr(checklist(entity_id, check_storage=name == "storage_space"), name))
    return test


configuration_check(module=NAME, code="C01", blocking=True, label=_("At least one active heading"),
                    message=_("Create the filing plan: at least one active heading."),
                    fix="/archives/plan")(_check("filing_plan"))
configuration_check(module=NAME, code="C02", blocking=True,
                    label=_("A retention schedule with at least one rule"),
                    message=_("Add the rules of your retention schedule (period, final action, legal reference)."),
                    fix="/archives/calendar")(_check("retention_rules"))
configuration_check(module=NAME, code="C03", blocking=True, label=_("File storage reachable"),
                    message=_("The file storage cannot be written: check it in Storage."),
                    fix="/archives/storage")(_check("storage_space"))
