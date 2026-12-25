"""Configuration checks of module 24 (docs/03-configuration.md §3.6)."""

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "marketing"


@configuration_check(module=M, code="C01", blocking=True, fix="/apps/marketing?r=lists", label=_("Mailing lists"),
                     message=_("Create at least one mailing list: it holds the consent of the people you write to."))
def has_list(entity_id: int) -> bool:
    from .models import MailingList

    return MailingList.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=M, code="C02", blocking=False, fix="/settings", label=_("Sending address"),
                     message=_("Set DEFAULT_FROM_EMAIL and the mail server so emails reach the inbox."))
def has_sender(entity_id: int) -> bool:
    from django.conf import settings

    return "localhost" not in str(getattr(settings, "DEFAULT_FROM_EMAIL", "localhost"))


@configuration_check(module=M, code="C03", blocking=False, fix="/apps/marketing?r=templates", label=_("Templates"),
                     message=_("Prepare at least one email template with the unsubscribe link."))
def has_template(entity_id: int) -> bool:
    from .models import MessageTemplate

    return MessageTemplate.objects.filter(entity_id=entity_id, is_active=True, channel="email").exists()
