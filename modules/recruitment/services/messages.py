"""F17 — message templates rendered with {{var}}, history per candidate (RG08 counts the answers)."""
from __future__ import annotations

import re

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext as _

from omni.core import audit

from ..models import Application, Candidate, CandidateMessage, MessageTemplate
from .common import actor_or_none, touch

VAR = re.compile(r"\{\{\s*([a-z_]+)\.([a-z_]+)\s*\}\}")


def context(candidate: Candidate, application: Application | None = None, **extra) -> dict[str, dict]:
    ctx = {"candidate": {"first_name": candidate.first_names or candidate.last_name,
                         "last_name": candidate.last_name},
           "entity": {"name": candidate.entity.name}}
    if application is not None:
        ctx["opening"] = {"title": application.opening.title, "number": application.opening.number}
    for k, v in extra.items():
        ctx[k] = v
    return ctx


def render(text: str, ctx: dict[str, dict]) -> str:
    return VAR.sub(lambda m: str(ctx.get(m.group(1), {}).get(m.group(2), m.group(0))), text or "")


@transaction.atomic
def send(*, actor, candidate: Candidate, application: Application | None = None,
         template: MessageTemplate | None = None, subject: str = "", body: str = "", **extra) -> CandidateMessage:
    """Record the message; delivery by module 5 when installed, otherwise « to send manually »."""
    if template is not None and template.entity_id != candidate.entity_id:
        raise ValidationError({"template": [_("Unknown value.")]})
    ctx = context(candidate, application, **extra)
    subject = render(subject or (template.subject if template else ""), ctx)
    body = render(body or (template.body if template else ""), ctx)
    if not subject.strip() or not body.strip():
        raise ValidationError({"body": [_("The message is empty.")]})
    if candidate.anonymized_at:
        raise ValidationError({"candidate": [_("An anonymised candidate cannot be contacted.")]})
    msg = CandidateMessage.objects.create(entity_id=candidate.entity_id, candidate=candidate,
                                         application=application, template=template, subject=subject[:200],
                                         body=body, created_by=actor_or_none(actor))
    touch(candidate)
    audit.log(actor=actor, action="recruitment.message", obj=msg, data={"template": template.code if template
                                                                         else None})
    return msg


def mark_sent(*, actor, message: CandidateMessage) -> CandidateMessage:
    message.status = CandidateMessage.Status.SENT
    message.save(update_fields=["status", "updated_at"])
    return message
