"""RG01 — a form whose destination is « workflows » starts the published circuit named in « target reference »
with the answers as data; the answer goes « in progress » and keeps the circuit's reference."""

import logging

from omni.events import bus

log = logging.getLogger(__name__)


def on_received(event: str, payload: dict) -> None:
    if payload.get("target") != "workflows" or not payload.get("target_ref"):
        return
    from modules.forms.models import Submission
    from modules.forms.services import link
    from modules.workflows import services as wf

    sub = Submission.objects.select_related("form").get(pk=payload["id"])
    inst = wf.start(
        entity_id=sub.entity_id,
        code=payload["target_ref"],
        subject=f"{sub.form.name} — {sub.number}",
        actor=None,
        data=dict(sub.data),
        source=("forms.submission", sub.pk, sub.number),
        system=True,
    )
    link(sub, f"workflows/instances/{inst.pk}")
    Submission.objects.filter(pk=sub.pk, status="received").update(status="in_progress")


def register() -> None:
    def safe(event, payload):
        try:
            on_received(event, payload)
        except Exception:  # noqa: BLE001
            log.exception("forms_workflows failed for %s", payload.get("id"))

    bus.subscribe("forms.submission.received", safe)
