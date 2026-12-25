"""Send a declaration to customs and follow it there."""
from __future__ import annotations

import datetime as dt
import logging
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from addons.connectors import services as conn
from addons.connectors.services import ProviderError
from modules.freight_forwarding import services as ff
from modules.freight_forwarding.models import Declaration
from modules.freight_forwarding.workflows import declaration_flow
from omni.core import audit
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting

from . import edi
from .models import CustomsSubmission
from .providers import PROVIDERS

NAME = "freight_customs_edi"
logger = logging.getLogger("omni.freight_customs_edi")
CONNECTOR = conn.Connector(name=NAME, label="Douane en ligne (Sydonia, GUCE)",
                           perm="freight_forwarding.view_declaration", providers=PROVIDERS, href="/freight/customs")
ORDER = ["sent", "registered", "assessed", "released"]
TRACK = {"registered": "customs_registered", "assessed": "customs_assessed", "released": "customs_released",
         "rejected": "customs_rejected"}


def conf(key: str, entity_id: int):
    return get_setting(NAME, key, entity=entity_id)


def message(decl: Declaration) -> str:
    return edi.build(decl, office=conf("office_code", decl.entity_id), declarant=conf("declarant_code", decl.entity_id))


def _note(sub: CustomsSubmission, status: str, note: str) -> None:
    sub.history = [*sub.history, {"at": timezone.now().isoformat(), "status": status, "note": note[:300]}]


def send(actor, decl: Declaration) -> CustomsSubmission:
    ensure_perm(actor, "freight_forwarding.change_declaration", entity_id=decl.entity_id)
    if decl.status != "draft":
        raise ValidationError({"declaration": "Seule une déclaration en brouillon part à la douane."})
    old = CustomsSubmission.objects.filter(declaration=decl).first()
    if old and old.status not in ("rejected", "error"):
        raise ValidationError({"declaration": "Déclaration déjà envoyée."})
    if not decl.lines.exists():
        raise ValidationError({"declaration": "La déclaration n'a aucun article."})
    p = CONNECTOR.provider(decl.entity_id)
    if p.missing():
        raise ValidationError({"declaration": "Clés manquantes : " + ", ".join(p.missing()) + "."})
    xml = message(decl)
    try:
        with conn.call(NAME, decl.entity_id, "envoyer la déclaration", provider=p.code) as n:
            ref = p.submit(xml)
            n["detail"] = f"dossier {decl.shipment.number} : n° {ref}"
    except ProviderError as e:
        raise ValidationError({"declaration": str(e)}) from None
    with transaction.atomic():
        if old:
            old.delete()
        sub = CustomsSubmission.objects.create(declaration=decl, entity_id=decl.entity_id, provider=p.code, ref=ref,
                                               status="registered", message=xml, sent_by=actor,
                                               demo_step=1)
        _note(sub, "registered", f"Enregistrée sous le n° {ref}.")
        sub.save(update_fields=["history"])
        declaration_flow.run(decl, "lodge", actor=actor, data={"customs_reference": ref})
        ff._event(decl.shipment, TRACK["registered"], actor, note=f"Déclaration {decl.regime} n° {ref}")
    return sub


def refresh(sub: CustomsSubmission, *, actor=None) -> CustomsSubmission:
    if sub.status in ("released", "rejected"):
        return sub
    p = PROVIDERS[sub.provider]
    with conn.call(NAME, sub.entity_id, "suivre la déclaration", provider=p.code, direction="in") as n:
        st = p.status(sub)
        n["detail"] = f"{sub.ref} : {st['status']}"
    sub.checked_at = timezone.now()
    actor = actor or sub.sent_by          # the scheduled check acts for whoever sent the declaration
    new = st["status"]
    decl = sub.declaration
    with transaction.atomic():
        if new == "rejected" and sub.status != "rejected":
            sub.status, sub.reason = "rejected", (st.get("reason") or st.get("note") or "")[:300]
            _note(sub, "rejected", sub.reason or "Rejetée par la douane.")
            ff._event(decl.shipment, TRACK["rejected"], actor, note=sub.reason, visible=False)
            audit.log(actor=actor, action="customs.rejected", obj=decl, entity_id=sub.entity_id, data={"ref": sub.ref})
        elif new in ORDER and ORDER.index(new) > ORDER.index(sub.status):
            if st.get("total"):
                sub.customs_total = Decimal(st["total"])
            if new in ("assessed", "released") and decl.status == "lodged":
                declaration_flow.run(decl, "assess", actor=actor, data={})
            if new == "released":
                sub.release_number = st.get("release_number", "")[:60]
            sub.status = new
            _note(sub, new, st.get("note") or "")
            ff._event(decl.shipment, TRACK[new], actor,
                      note=sub.release_number if new == "released" else st.get("note", ""))
        sub.demo_step += 1
        sub.save()
    return sub


def refresh_all() -> int:
    n = 0
    since = timezone.now() - dt.timedelta(days=90)
    for sub in CustomsSubmission.objects.filter(status__in=["registered", "assessed", "sent"], sent_at__gte=since):
        try:
            refresh(sub)
            n += 1
        except Exception:
            logger.exception("customs refresh %s", sub.pk)
    return n


def _row(d: Declaration, sub: CustomsSubmission | None) -> dict:
    diff = None
    if sub and sub.customs_total is not None:
        diff = str(sub.customs_total - d.total)
    return {"id": d.pk, "shipment": d.shipment.number, "shipment_id": d.shipment_id, "customer": str(d.shipment.customer),  # noqa: E501
            "regime": d.regime, "status": d.status, "status_label": d.get_status_display(), "total": str(d.total),
            "lines": d.lines.count(), "submission": None if sub is None else {
                "status": sub.status, "status_label": sub.get_status_display(), "ref": sub.ref, "provider": sub.provider,  # noqa: E501
                "customs_total": str(sub.customs_total) if sub.customs_total is not None else None, "difference": diff,
                "release_number": sub.release_number, "reason": sub.reason, "history": sub.history,
                "sent_at": sub.sent_at.isoformat()}}


def overview(actor, entity_id: int) -> dict:
    ensure_perm(actor, "freight_forwarding.view_declaration", entity_id=entity_id)
    decls = list(Declaration.objects.filter(entity_id=entity_id).select_related("shipment", "shipment__customer")
                 .order_by("-pk")[:100])
    subs = {s.declaration_id: s for s in CustomsSubmission.objects.filter(declaration__in=decls)}
    return {"provider": conf("provider", entity_id), "office": conf("office_code", entity_id),
            "items": [_row(d, subs.get(d.pk)) for d in decls]}


def get_decl(actor, pk) -> Declaration:
    d = Declaration.objects.filter(pk=pk).select_related("shipment").first()
    if d is None:
        raise ValidationError({"declaration": "Déclaration introuvable."})
    ensure_perm(actor, "freight_forwarding.view_declaration", entity_id=d.entity_id)
    return d


def register() -> None:
    conn.register(CONNECTOR)
