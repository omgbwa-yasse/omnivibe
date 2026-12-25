"""A « Signature » step of a workflow signed with the electronic signature of documents_sign."""

from __future__ import annotations

import logging

from addons.documents_sign.helpers import send
from omni.core.activation import is_enabled
from omni.core.settings import get_setting

log = logging.getLogger(__name__)
NAME = "workflows_sign"
SOURCE = "workflows.signature"


def body(task) -> str:
    from modules.workflows.services import pieces_digest

    i = task.instance
    lines = [f"Demande : {i.number} — {i.subject}", f"Circuit : {i.definition}", f"Étape : {task.step}"]
    if i.requester:
        lines.append(f"Demandeur : {i.requester.get_full_name() or i.requester.get_username()}")
    for k, v in (i.data or {}).items():
        lines.append(f"{k} : {v}")
    pieces = list(i.items.filter(is_current=True).values_list("name", "version"))
    if pieces:
        lines += ["", "Pièces :"] + [f"• {n} (version {v})" for n, v in pieces]
    lines += ["", f"Empreinte des pièces (SHA-256) : {pieces_digest(i)}"]
    return "\n".join(lines)


def on_step(event: str, payload: dict) -> None:
    from modules.workflows.models import Signature

    task_id = payload.get("task_id")
    sig = (
        Signature.objects.select_related("task__instance__definition", "task__step", "signer")
        .filter(task_id=task_id, status="pending")
        .first()
    )
    if sig is None or not is_enabled(NAME, sig.entity_id) or not sig.signer.email:
        return
    try:
        send(
            actor=sig.task.instance.requester or sig.signer,
            entity_id=sig.entity_id,
            source_type=SOURCE,
            source_id=sig.pk,
            title=f"{sig.task.instance.number} — {sig.task.step}"[:200],
            body=body(sig.task),
            signers=[{"name": sig.signer.get_full_name() or sig.signer.get_username(), "email": sig.signer.email}],
            check_perm=False,
        )
    except Exception:  # noqa: BLE001 - the in-app signature stays possible
        log.exception("workflows_sign %s", sig.pk)


def on_done(req, status: str) -> None:
    if req.source_type != SOURCE:
        return
    from modules.workflows import services as wf
    from modules.workflows.models import Signature

    sig = Signature.objects.select_related("task", "signer").filter(pk=req.source_id, status="pending").first()
    if sig is None:
        return
    if status == "declined":
        reason = next((s.declined_reason for s in req.signers.all() if s.status == "declined"), "") or "Refus"
        wf.refuse_signature(sig, sig.signer, {"comment": f"Refus de signature électronique : {reason}"})
        return
    wf.sign(sig, sig.signer, {"comment": f"Signé électroniquement (demande {req.pk})"})
    if get_setting(NAME, "approve_on_signature", entity=sig.entity_id):
        wf.decide(sig.task, sig.signer, {"comment": "Document signé électroniquement."})
