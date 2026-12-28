"""RG01 — an answer with an email or a phone is attached to the matching contact (created if missing).
RG02 — with P01, only answers given with consent create a contact."""

import logging

from omni.core.settings import get_setting
from omni.events import bus

log = logging.getLogger(__name__)


def on_received(event: str, payload: dict) -> None:
    from modules.forms.models import Submission
    from modules.forms.services import link, mapped
    from modules.website.services import contact_for

    sub = Submission.objects.select_related("form").filter(pk=payload["id"]).first()
    if sub is None or sub.contact_id:
        return
    if get_setting("forms_contacts", "require_consent", entity=sub.entity_id) and not sub.consent:
        return
    m = mapped(sub)
    if not (m.get("email") or m.get("phone")):
        return
    c = contact_for(
        entity_id=sub.entity_id,
        name=str(m.get("name") or m.get("company") or ""),
        email=str(m.get("email") or ""),
        phone=str(m.get("phone") or ""),
    )
    link(sub, sub.linked_ref or f"contacts/{c.pk}", contact=c)


def register() -> None:
    def safe(event, payload):
        try:
            on_received(event, payload)
        except Exception:  # noqa: BLE001 — the answer is already saved; never break the form
            log.exception("forms_contacts failed for %s", payload.get("id"))

    bus.subscribe("forms.submission.received", safe)
