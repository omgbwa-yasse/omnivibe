"""Configuration checks of module 73 (docs/03-configuration.md §3.6)."""

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "communication"


@configuration_check(module=M, code="C01", blocking=True, fix="/apps/communication?r=channels",
                     label=_("Inbox channels"), message=_("Declare at least one channel of the inbox."))
def has_channel(entity_id: int) -> bool:
    from .models import InboxChannel

    return InboxChannel.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=M, code="C02", blocking=False, fix="/apps/communication?r=channel-agents",
                     label=_("Agents"), message=_("Give each channel its agents, or a default agent."))
def has_agents(entity_id: int) -> bool:
    from .models import ChannelAgent, InboxChannel

    for ch in InboxChannel.objects.filter(entity_id=entity_id, is_active=True):
        if not ch.default_assignee_id and not ChannelAgent.objects.filter(channel=ch, is_active=True).exists():
            return False
    return True


@configuration_check(module=M, code="C03", blocking=False, fix="/apps/communication?r=media-contacts",
                     label=_("Press contacts"), message=_("Add the journalists you send press releases to."))
def has_media(entity_id: int) -> bool:
    from .models import MediaContact

    return MediaContact.objects.filter(entity_id=entity_id, is_active=True).exists()
