"""Configuration checks of module 147 (docs/03-configuration.md §3.6)."""
from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "office"


@configuration_check(module=M, code="C01", blocking=False, fix="/marketplace", label=_("Editors"),
                     message=_("Install at least one editor (Notes, Word, Excel, PowerPoint)."))
def has_editor(entity_id: int) -> bool:
    from .kinds import enabled
    return bool(enabled(entity_id))
