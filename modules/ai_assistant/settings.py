"""Parameters P01–P06 and configuration checks C01–C02 of module 8."""
from __future__ import annotations

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check
from omni.core.settings import get_setting

NAME = "ai_assistant"


def setting(key: str, entity_id: int, user=None):
    return get_setting(NAME, key, entity=entity_id, user=user)


@configuration_check(module=NAME, code="C01", blocking=True, label=_("At least one working AI provider"),
                     message=_("Add an AI provider and test the connection."), fix="/assistant/settings")
def has_provider(entity_id: int) -> bool:
    from .models import AiProvider
    return AiProvider.objects.filter(entity_id=entity_id, is_active=True, last_check_ok=True).exists()


@configuration_check(module=NAME, code="C02", blocking=True, label=_("Chat profile has a model"),
                     message=_("Choose the model of the chat profile."), fix="/assistant/settings")
def chat_has_model(entity_id: int) -> bool:
    from .models import UsageProfile
    return UsageProfile.objects.filter(entity_id=entity_id, code="chat", model__isnull=False,
                                       model__is_active=True).exists()
