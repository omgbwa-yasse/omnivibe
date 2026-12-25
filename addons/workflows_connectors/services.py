"""Inbound hooks → events and circuits; Omni events → messages to outside services."""
from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import json
import logging
import re
from urllib.parse import urlsplit

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from addons.connectors import services as conn
from addons.connectors.services import Provider
from modules.api import webhooks as safe
from modules.workflows import services as wf
from modules.workflows.models import WorkflowDefinition
from omni.core.activation import is_enabled
from omni.core.permissions import ensure_perm
from omni.core.secrets import decrypt_json, encrypt_json
from omni.core.settings import get_setting
from omni.events import bus

from .models import InboundCall, InboundHook, OutboundAction, OutboundRun

NAME = "workflows_connectors"
EVENT = "workflows_connectors.received"
MANAGE, VIEW = "workflows.change_trigger", "workflows.view_trigger"
BACKOFF = [60, 300, 1800, 7200]
logger = logging.getLogger("omni.workflows_connectors")


class Demo(Provider):
    code, label, demo = "demo", "Démonstration (rien n'est envoyé)", True


class Http(Provider):
    code, label = "http", "Envoi réel (HTTPS)"

    def ping(self, entity_id: int) -> str:
        return "Les actions partent vers leurs adresses ; testez chaque action depuis l'écran des connecteurs."


PROVIDERS = {"demo": Demo(), "http": Http()}
CONNECTOR = conn.Connector(name=NAME, label="Connecteurs des circuits (webhooks, Slack, Teams)", perm=VIEW,
                           providers=PROVIDERS, href="/workflows/connectors")


def conf(key: str, entity_id: int):
    return get_setting(NAME, key, entity=entity_id)


def _secret(text: str) -> str:
    return decrypt_json(text).get("v", "") if text else ""


# ── In ────────────────────────────────────────────────────────────────────────────────────────
def save_hook(actor, entity_id: int, data: dict) -> InboundHook:
    ensure_perm(actor, MANAGE, entity_id=entity_id)
    code = str(data.get("code") or "").strip().lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{1,39}", code):
        raise ValidationError({"code": "Code : 2 à 40 lettres minuscules, chiffres, tirets."})
    name = str(data.get("name") or "").strip()[:120] or code
    start_code = str(data.get("start_code") or "").strip()[:40]
    if start_code and not WorkflowDefinition.objects.filter(entity_id=entity_id, code=start_code,
                                                              status="published").exists():
        raise ValidationError({"start_code": f"Aucun circuit publié avec le code {start_code}."})
    secret = str(data.get("secret") or "")
    hook, _ = InboundHook.objects.update_or_create(entity_id=entity_id, code=code, defaults={
        "name": name, "start_code": start_code, "created_by": actor, "active": True,
        **({"secret": encrypt_json({"v": secret})} if secret else {})})
    return hook


def delete_hook(actor, entity_id: int, pk) -> None:
    ensure_perm(actor, MANAGE, entity_id=entity_id)
    InboundHook.objects.filter(entity_id=entity_id, pk=pk).delete()


def _flat(data, prefix: str = "", out: dict | None = None, depth: int = 0) -> dict:
    out = {} if out is None else out
    if isinstance(data, dict) and depth < 3:
        for k, v in list(data.items())[:100]:
            _flat(v, f"{prefix}{k}." if isinstance(v, dict) else f"{prefix}{k}", out, depth + 1)
    elif isinstance(data, (str, int, float, bool)) or data is None:
        out[prefix.rstrip(".")] = data if not isinstance(data, str) else data[:1000]
    return out


def receive(token, body: bytes, signature: str) -> dict:
    hook = InboundHook.objects.filter(token=token, active=True).first()
    if hook is None or not is_enabled(NAME, hook.entity_id):
        raise ValidationError({"token": "Adresse inconnue."})
    limit = int(conf("max_inbound_kb", hook.entity_id)) * 1024
    secret = _secret(hook.secret)

    def refuse(why: str):
        InboundCall.objects.create(hook=hook, status="refused", result=why)
        raise ValidationError({"body": why})
    if len(body) > limit:
        refuse("Message trop gros.")
    if secret:
        want = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(want, signature or ""):
            refuse("Signature invalide.")
    try:
        data = json.loads(body or b"{}")
    except ValueError:
        refuse("Le corps doit être du JSON.")
    fields = _flat(data if isinstance(data, dict) else {"value": data})
    payload = {**{k: v for k, v in fields.items() if k not in ("entity_id", "hook", "id")},
               "entity_id": hook.entity_id, "hook": hook.code, "id": f"{hook.code}-{hook.received + 1}"}
    result = []
    with conn.call(NAME, hook.entity_id, f"webhook reçu « {hook.code} »", provider="inbound", direction="in") as note:
        if hook.start_code:
            i = wf.start(entity_id=hook.entity_id, code=hook.start_code, actor=None, system=True,
                         subject=str(fields.get("subject") or fields.get("title") or hook.name)[:200],
                         data={k: v for k, v in fields.items() if v is not None},
                         source=(EVENT, payload["id"], hook.name))
            result.append(f"circuit {i.number}")
        transaction.on_commit(lambda: bus.publish(EVENT, payload))
        result.append("événement publié")
        note["detail"] = ", ".join(result)
    hook.received += 1
    hook.last_received_at = timezone.now()
    hook.save(update_fields=["received", "last_received_at"])
    InboundCall.objects.create(hook=hook, status="ok", data=fields, result=", ".join(result)[:300])
    return {"ok": True, "result": result}


# ── Out ───────────────────────────────────────────────────────────────────────────────────────
def fill(template: str, data: dict, *, json_safe: bool) -> str:
    def value(m):
        v = wf._get(data, m.group(1))
        text = "" if v is None else str(v)
        return json.dumps(text)[1:-1] if json_safe else text
    return re.sub(r"\{([a-zA-Z0-9_.]+)\}", value, template)


def body_of(action: OutboundAction, data: dict) -> str:
    if action.preset == "json":
        return fill(action.template, data, json_safe=True)
    text = fill(action.template, data, json_safe=False)
    return json.dumps({"text": text}, ensure_ascii=False)


def save_action(actor, entity_id: int, data: dict, pk=None) -> OutboundAction:
    ensure_perm(actor, MANAGE, entity_id=entity_id)
    a = OutboundAction.objects.filter(entity_id=entity_id, pk=pk).first() if pk else None
    a = a or OutboundAction(entity_id=entity_id, created_by=actor)
    a.name = str(data.get("name") or "").strip()[:120]
    a.event = str(data.get("event") or "").strip()[:120]
    a.preset = data.get("preset") if data.get("preset") in dict(OutboundAction.PRESETS) else "slack"
    a.template = str(data.get("template") or "").strip()
    if not a.name or not a.event or not a.template:
        raise ValidationError({"action": "Nom, événement et message sont obligatoires."})
    if not a.event.endswith("*") and a.event not in bus.catalog:
        raise ValidationError({"event": f"Événement inconnu : {a.event}."})
    conds = data.get("conditions") or []
    if isinstance(conds, str):
        try:
            conds = json.loads(conds) if conds.strip() else []
        except ValueError:
            raise ValidationError({"conditions": "Conditions : JSON invalide."}) from None
    wf.validate_conditions(conds, "conditions")
    a.conditions = conds
    if a.preset == "json":
        try:
            json.loads(fill(a.template, {}, json_safe=True))
        except ValueError:
            raise ValidationError({"template": "Le modèle doit donner un JSON valide."}) from None
    url = str(data.get("url") or "").strip()
    if url or not a.pk:
        safe.check_url(url)
        a.url, a.host = encrypt_json({"v": url}), urlsplit(url).hostname or ""
    if data.get("secret"):
        a.secret = encrypt_json({"v": str(data["secret"])})
    a.active = str(data.get("active", "1")) not in ("0", "false", "False")
    a.save()
    return a


def delete_action(actor, entity_id: int, pk) -> None:
    ensure_perm(actor, MANAGE, entity_id=entity_id)
    OutboundAction.objects.filter(entity_id=entity_id, pk=pk).delete()


def _matches(a: OutboundAction, event: str) -> bool:
    return a.event == event or (a.event.endswith("*") and event.startswith(a.event[:-1]))


def on_event(event: str, payload: dict) -> None:
    entity_id = payload.get("entity_id")
    if not entity_id:
        return
    try:
        if not is_enabled(NAME, int(entity_id)):
            return
        actions = [a for a in OutboundAction.objects.filter(entity_id=entity_id, active=True) if _matches(a, event)]
    except Exception:
        return
    ids = []
    for a in actions:
        if not wf.holds(a.conditions, payload, "all"):
            continue
        run = OutboundRun.objects.create(action=a, event=event, object_id=str(payload.get("id", ""))[:64],
                                         body=body_of(a, {**payload, "event": event}))
        ids.append(run.pk)
    if ids:
        transaction.on_commit(lambda: [deliver(OutboundRun.objects.get(pk=i)) for i in ids])


def deliver(run: OutboundRun) -> OutboundRun:
    a = run.action
    p = PROVIDERS[conf("provider", a.entity_id)]
    run.attempts += 1
    if p.demo:
        run.status, run.next_try_at = "simulated", None
        run.save()
        return run
    body = run.body.encode()
    headers = {"Content-Type": "application/json; charset=utf-8", "User-Agent": "Omni-Workflows"}
    secret = _secret(a.secret)
    if secret:
        headers["X-Omni-Signature"] = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    try:
        with conn.call(NAME, a.entity_id, f"action « {a.name} »", provider="http") as note:
            code = safe.post(_secret(a.url), body, headers)
            note["detail"] = f"{a.host} : HTTP {code}"
            if code >= 400:
                raise RuntimeError(f"HTTP {code}")
        run.status, run.response_code, run.error, run.next_try_at = "done", code, "", None
    except Exception as e:
        run.error = str(e)[:300]
        if run.attempts <= len(BACKOFF):
            run.status = "pending"
            run.next_try_at = timezone.now() + dt.timedelta(seconds=BACKOFF[run.attempts - 1])
        else:
            run.status, run.next_try_at = "failed", None
    run.save()
    return run


def retry_due() -> int:
    n = 0
    for run in OutboundRun.objects.filter(status="pending", next_try_at__lte=timezone.now()).select_related("action")[:200]:  # noqa: E501
        deliver(run)
        n += 1
    return n


def test_action(actor, entity_id: int, pk) -> OutboundRun:
    ensure_perm(actor, MANAGE, entity_id=entity_id)
    a = OutboundAction.objects.filter(entity_id=entity_id, pk=pk).first()
    if a is None:
        raise ValidationError({"action": "Action inconnue."})
    sample = {"entity_id": entity_id, "id": "test", "event": a.event.rstrip("*") or "test", "number": "TEST-001",
              "title": "Message de test d'Omni", "amount": "10000"}
    run = OutboundRun.objects.create(action=a, event="test", object_id="test", body=body_of(a, sample))
    return deliver(run)


# ── Screen ────────────────────────────────────────────────────────────────────────────────────
def overview(actor, entity_id: int) -> dict:
    ensure_perm(actor, VIEW, entity_id=entity_id)
    from addons.calendar_sync.services import api_url
    hooks = [{"id": h.pk, "name": h.name, "code": h.code, "url": f"{api_url()}/workflows_connectors/in/{h.token}",
              "signed": bool(h.secret), "start_code": h.start_code, "received": h.received,
              "last": h.last_received_at.isoformat() if h.last_received_at else None,
              "calls": [{"at": c.at.isoformat(), "status": c.status, "result": c.result,
                         "data": json.dumps(c.data, ensure_ascii=False)[:300]} for c in h.calls.all()[:5]]}
             for h in InboundHook.objects.filter(entity_id=entity_id).order_by("name")]
    actions = [{"id": a.pk, "name": a.name, "event": a.event, "preset": a.get_preset_display(), "host": a.host,
                "template": a.template, "conditions": a.conditions, "active": a.active, "signed": bool(a.secret),
                "runs": [{"at": r.at.isoformat(), "event": r.event, "status": r.status,
                          "status_label": r.get_status_display(), "code": r.response_code, "error": r.error,
                          "body": r.body[:500]} for r in a.runs.all()[:5]]}
               for a in OutboundAction.objects.filter(entity_id=entity_id).order_by("name")]
    return {"provider": conf("provider", entity_id), "hooks": hooks, "actions": actions,
            "events": sorted(e for e in bus.catalog if not e.startswith("connectors."))}


def register() -> None:
    conn.register(CONNECTOR)
