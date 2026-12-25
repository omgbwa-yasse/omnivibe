"""Add-on « E-mail → courrier arrivé » (138 → 116): a received e-mail is registered as incoming mail, channel
« e-mail », with its sender as correspondent (an existing contact of the same address, otherwise a new one).

Rules: MR1 only received e-mails, once; MR2 the reader of the mailbox who has the right to register mail in 116;
MR3 the Message-ID is kept as « their reference », the text and the list of attachments as summary;
MR4 with P41, the e-mails received in a shared mailbox are registered automatically by its owner."""

from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.webmail import services as wm
from modules.webmail.models import EmailMessage
from omni.core.permissions import PermissionDenied
from omni.core.settings import get_setting

from .models import RegisteredEmail


def correspondent(m: EmailMessage, actor):
    from modules.contacts.models import Contact
    from modules.contacts.services.contact import create_contact
    found = Contact.objects.filter(entity_id=m.entity_id, email__iexact=m.from_address,
                                   archived_at__isnull=True).order_by("pk").first()
    if found:
        return found
    return create_contact(actor=actor, entity_id=m.entity_id, kind="person",
                          name=(m.from_name or m.from_address)[:200], email=m.from_address, allow_duplicate=True)


@transaction.atomic
def register(*, message: EmailMessage, actor, unit_id: int | None = None) -> RegisteredEmail:
    from modules.correspondence.models import Mail
    from modules.correspondence.services.mail import register_mail
    if not message.incoming:
        raise ValidationError({"message_id": [_("Only a received e-mail is registered as incoming mail.")]})   # MR1
    if RegisteredEmail.objects.filter(message=message).exists():
        raise ValidationError({"message_id": [_("This e-mail is already registered.")]})
    wm.need_read(message.account, actor)                                                                    # MR2
    names = [a.filename for a in message.attachments.all()]
    summary = (message.body_text or "").strip()[:4000]
    if names:
        summary += "\n\n" + _("Attachments: %(n)s") % {"n": ", ".join(names)}
    mail = register_mail(actor=actor, entity_id=message.entity_id, direction=Mail.Direction.INCOMING,
                         correspondent_id=correspondent(message, actor).pk, subject=(message.subject or "—")[:255],
                         date=timezone.localtime(message.sent_at).date() if message.sent_at else None,
                         their_reference=message.message_id[:100], channel=Mail.Channel.EMAIL,
                         summary=summary, assigned_unit_id=unit_id)                                         # MR3
    link = RegisteredEmail.objects.create(entity_id=message.entity_id, message=message, mail_id=str(mail.pk),
                                          mail_number=mail.number, registered_by=actor)
    EmailMessage.objects.filter(pk=message.pk).update(is_flagged=True)
    return link


def on_received(event: str, payload: dict) -> None:
    """MR4: automatic registration for shared mailboxes when P41 is on."""
    entity_id = payload.get("entity_id")
    if not get_setting("webmail", "registry.auto_shared", entity=entity_id):
        return
    m = EmailMessage.objects.filter(pk=payload.get("id")).select_related("account").first()
    if m is None or not m.account.shared or m.account.owner is None:
        return
    try:
        register(message=m, actor=m.account.owner)
    except (ValidationError, PermissionDenied):
        pass
