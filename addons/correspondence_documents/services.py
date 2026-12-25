"""Attach files to a mail by filing them in the archives (module 14), with the mail as origin."""
from __future__ import annotations

from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _

from modules.archives.models import Document
from modules.archives.selectors import is_configured
from modules.archives.services import archive as archives

SOURCE = "correspondence.mail"


def attach_to_mail(*, mail, actor, upload, node_id: int, title: str = "") -> Document:
    """File `upload` in heading `node_id`; refused while the archives are not configured."""
    if not is_configured(mail.entity_id):
        raise ValidationError({"__all__": [_("Attachments need the archives to be configured first.")]})
    return archives.file_document(
        actor=actor, entity_id=mail.entity_id, node_id=node_id, upload=upload,
        title=title.strip() or f"{mail.number} — {getattr(upload, 'name', '')}",
        document_date=mail.date, confidential=mail.confidential, source=(SOURCE, str(mail.id), mail.number))
