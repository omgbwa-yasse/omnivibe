"""Configuration checks of module 15 (docs/03-configuration.md)."""

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "chat"


@configuration_check(module=M, code="C01", blocking=False, fix="/apps/chat/channels",
                     label=_("A public channel"), message=_("Keep at least one public channel open to everyone."))
def has_public(entity_id: int) -> bool:
    from .models import Channel
    return Channel.objects.filter(entity_id=entity_id, kind="public", status="active").exists()
