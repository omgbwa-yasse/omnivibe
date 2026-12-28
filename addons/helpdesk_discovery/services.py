"""Network discovery.

RG01 — an agent reports with its own token (shown once, kept hashed), up to 200 machines per report.
RG02 — a machine is matched by serial number, then host name (case ignored); its hardware and system fields are
       updated through the helpdesk module's own service (update_asset) in the agent owner's name, only when they
       changed; the changes are kept.
RG03 — an unknown machine is created through the module's service (create_asset, type of the agent) when
       `create_new`, else listed as new for the IT team.
RG04 — software found that is in the register with no licence of the entity is listed as "without licence";
       nothing is bought nor assigned automatically.
"""
from __future__ import annotations

import hashlib
import secrets

from django.db.models import Q
from django.utils import timezone

from omni.sector import emit

from .models import Agent, Discovery

FIELDS = ("serial_number", "manufacturer", "model_ref", "hostname", "os")
MAX = 200


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def rotate(agent: Agent, *, actor=None, **_):
    token = "disc_" + secrets.token_urlsafe(24)
    agent.token_hash, agent.token_hint = digest(token), token[-6:]
    agent.save()
    return {"token": token, "message": "Copy this token now: it is not shown again."}


def by_token(token: str) -> Agent | None:
    return Agent.objects.filter(token_hash=digest(token or ""), is_active=True).select_related("owner").first() \
        if token else None


def _match(entity_id: int, m: dict):
    from modules.helpdesk.models import Asset
    qs = Asset.objects.filter(entity_id=entity_id).exclude(status="retired")
    serial, host = (m.get("serial_number") or "").strip(), (m.get("hostname") or "").strip()
    if serial:
        a = qs.filter(serial_number__iexact=serial).first()
        if a:
            return a
    return qs.filter(hostname__iexact=host).first() if host else None


def _unlicensed(entity_id: int, software: list) -> list[str]:
    from modules.helpdesk.models import Software
    out = []
    for s in software or []:
        name = (s.get("name") if isinstance(s, dict) else str(s)).strip()
        sw = Software.objects.filter(entity_id=entity_id, name__iexact=name).first() if name else None
        if sw is not None and not sw.licenses.exists():
            out.append(name)
    return out


def report(agent: Agent, machines: list[dict]) -> list[Discovery]:
    from modules.helpdesk.services.inventory import create_asset, update_asset
    out = []
    for m in machines[:MAX]:
        data = {f: str(m.get(f) or "").strip()[:120] for f in FIELDS}
        if not data["hostname"] and not data["serial_number"]:
            continue
        asset = _match(agent.entity_id, data)
        d = Discovery(entity_id=agent.entity_id, agent=agent, mac=str(m.get("mac") or "")[:40],
                      ip=str(m.get("ip") or "")[:45], software=m.get("software") or [], **data)
        if asset is not None:
            changes = {f: [getattr(asset, f), v] for f, v in data.items() if v and getattr(asset, f) != v}
            if changes:
                update_asset(actor=agent.owner, asset=asset, changes={f: v[1] for f, v in changes.items()})
            d.asset, d.changes, d.result = asset, changes, Discovery.Result.UPDATED
        elif agent.create_new:
            d.asset = create_asset(actor=agent.owner, entity_id=agent.entity_id, type_id=agent.asset_type_id,
                                   name=data["hostname"] or data["serial_number"],
                                   **{f: v for f, v in data.items() if v})
            d.result = Discovery.Result.CREATED
        else:
            d.result = Discovery.Result.NEW
        d.unlicensed = _unlicensed(agent.entity_id, d.software)
        d.save()
        out.append(d)
    agent.last_report = timezone.now()
    agent.save()
    emit("helpdesk_discovery.reported", agent, machines=len(out),
         new=sum(1 for d in out if d.result != Discovery.Result.UPDATED))
    return out
