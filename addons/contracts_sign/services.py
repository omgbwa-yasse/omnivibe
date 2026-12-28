"""Contracts and amendments sent for electronic signature; a signed draft contract comes into force."""

from __future__ import annotations

from django.core.exceptions import PermissionDenied, ValidationError

from addons.documents_sign.helpers import requests_for, send
from omni.core.activation import is_enabled
from omni.core.permissions import accessible_entities, has_perm
from omni.core.settings import get_setting

NAME = "contracts_sign"


def _contract(user, pk):
    from modules.contracts.models import Contract

    c = Contract.objects.select_related("party", "type").filter(pk=pk, entity__in=accessible_entities(user)).first()
    if c is None or not has_perm(user, "contracts.view", entity_id=c.entity_id):
        return None
    return c


def body(c) -> str:
    lines = [f"Contrat : {c.title}", f"Type : {c.type}", f"Partie : {c.party.name}", f"Début : {c.start_date:%d/%m/%Y}"]
    if c.end_date:
        lines.append(f"Fin : {c.end_date:%d/%m/%Y}")
    if getattr(c, "amount", None):
        lines.append(f"Montant : {c.amount}")
    lines += ["", "Les parties approuvent le présent contrat et le signent électroniquement."]
    for a in c.amendments.all():
        lines += ["", f"Avenant du {a.date:%d/%m/%Y} : {a.description}"]
    return "\n".join(lines)


def default_signers(c, actor) -> list[dict]:
    party = {"name": c.party.name, "email": c.party.email or "", "phone": c.party.phone or ""}
    me = {"name": actor.get_full_name() or actor.get_username(), "email": actor.email or "", "phone": ""}
    return [s for s in (me, party) if s["email"] or s["phone"]]


def start(*, actor, contract, signers: list[dict] | None = None, amendment=None):
    if not is_enabled(NAME, contract.entity_id):
        raise PermissionDenied(NAME)
    if not has_perm(actor, "contracts.operate", entity_id=contract.entity_id):
        raise PermissionDenied("contracts.operate")
    signers = signers
    if not signers:
        raise ValidationError({"signers": ["Indiquez l'e-mail du signataire : ni vous ni le client n'avez d'adresse."]})
    if amendment is not None:
        title = f"Avenant du {amendment.date:%d/%m/%Y} — {contract.title}"
        text = f"Avenant au contrat « {contract.title} » ({contract.party.name})\n\n{amendment.description}"
        if amendment.new_end_date:
            text += f"\n\nNouvelle fin : {amendment.new_end_date:%d/%m/%Y}"
        return send(
            actor=actor,
            entity_id=contract.entity_id,
            source_type="contracts.amendment",
            source_id=amendment.pk,
            title=title,
            body=text,
            signers=signers,
            check_perm=False,
        )
    return send(
        actor=actor,
        entity_id=contract.entity_id,
        source_type="contracts.contract",
        source_id=contract.pk,
        title=f"Contrat — {contract.title}",
        body=body(contract),
        signers=signers,
        check_perm=False,
    )


def on_done(req, status: str) -> None:
    if status != "signed" or req.source_type != "contracts.contract":
        return
    from modules.contracts import services as cs
    from modules.contracts.models import Contract

    c = Contract.objects.filter(pk=req.source_id).first()
    if c and c.state == Contract.State.DRAFT and get_setting(NAME, "activate_on_signature", entity=c.entity_id):
        cs.sign(c, signed_on=req.completed_at.date() if req.completed_at else None)


def status(user, contract) -> dict:
    return {
        "contract": requests_for("contracts.contract", contract.pk),
        "amendment_requests": {str(a.pk): requests_for("contracts.amendment", a.pk) for a in contract.amendments.all()},
    }


def record_link(user, pk) -> list[dict]:
    c = _contract(user, pk)
    if c is None or not is_enabled(NAME, c.entity_id):
        return []
    return [{"label": "Signature électronique", "href": f"/contracts/sign/{c.pk}", "icon": "pen-line"}]
