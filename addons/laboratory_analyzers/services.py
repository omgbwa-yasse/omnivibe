"""Receive analyser messages and write the values into the requests of module 40."""
from __future__ import annotations

import hmac
import random
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from addons.connectors import services as conn
from modules.laboratory.models import LabRequest, LabResult, LabTest
from modules.laboratory.services import validate_result
from omni.core import audit
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting

from . import parsers
from .models import Analyzer, AnalyzerMessage
from .providers import PROVIDERS

NAME = "laboratory_analyzers"
VIEW, MANAGE, ENTER = "laboratory.view_labrequest", "laboratory.change_labtest", "laboratory.analyse_labrequest"
CONNECTOR = conn.Connector(name=NAME, label="Automates de laboratoire (HL7, ASTM)", perm=VIEW, providers=PROVIDERS,
                           href="/laboratory/analyzers")
MAX = 512 * 1024


def _number(v: str) -> Decimal | None:
    try:
        d = Decimal(v.replace(",", ".").lstrip("<>=").strip())
    except (InvalidOperation, AttributeError):
        return None
    return d if d.is_finite() else None


def _fill(analyzer: Analyzer, sample: str, results: list[dict], overwrite: bool) -> tuple[int, list[str]]:
    problems: list[str] = []
    req = LabRequest.objects.filter(entity_id=analyzer.entity_id, number=sample).first()
    if req is None:
        return 0, [f"Échantillon {sample or '(sans numéro)'} : aucune demande avec ce numéro."]
    if req.status not in ("requested", "collected", "analysed"):
        return 0, [f"Échantillon {sample} : compte rendu déjà validé, rien n'a changé."]
    rows = {r.test.code: r for r in LabResult.objects.filter(request=req).select_related("test", "request")}
    n = 0
    for item in results:
        code = analyzer.code_map.get(item["code"], item["code"])
        r = rows.get(code)
        if r is None:
            problems.append(f"Échantillon {sample} : l'analyse {item['code']} n'est pas demandée.")
            continue
        if r.has_result and not overwrite:
            problems.append(f"Échantillon {sample} : {r.test.name} déjà saisi, gardé.")
            continue
        num = _number(item["value"])
        if num is not None and not r.test.ref_text:
            r.value, r.text_value = num, ""
        else:
            r.value, r.text_value = None, item["value"][:255]
        if not r.has_result:
            continue
        validate_result(r)
        r.comment = (r.comment or f"Automate {analyzer.name}")[:255]
        r.updated_by = None
        r.save(update_fields=["value", "text_value", "unit", "reference", "flag", "comment", "updated_by"])
        n += 1
    return n, problems


@transaction.atomic
def ingest(analyzer: Analyzer, text: str, *, channel: str = "http") -> tuple[AnalyzerMessage, dict]:
    if not analyzer.active:
        raise ValidationError({"analyzer": "Automate désactivé."})
    if len(text) > MAX:
        raise ValidationError({"message": "Message trop long."})
    msg = AnalyzerMessage(analyzer=analyzer, entity_id=analyzer.entity_id, channel=channel, raw=text)
    header: dict = {}
    try:
        with conn.call(NAME, analyzer.entity_id, f"message {analyzer.protocol.upper()}", provider=channel,
                       direction="in") as note:
            samples, header = parsers.parse(analyzer.protocol, text)
            overwrite = bool(get_setting(NAME, "overwrite", entity=analyzer.entity_id))
            for s in samples:
                n, p = _fill(analyzer, s["sample"], s["results"], overwrite)
                msg.filled += n
                msg.problems += p
            msg.samples = [s["sample"] for s in samples]
            note["detail"] = f"{msg.filled} résultat(s) pour {len(samples)} échantillon(s)"
    except parsers.ParseError as e:
        msg.status, msg.problems = "error", [str(e)]
    else:
        msg.status = "ok" if not msg.problems else ("partial" if msg.filled else "error")
        if not samples:
            msg.status, msg.problems = "error", ["Aucun résultat dans le message."]
    msg.save()
    Analyzer.objects.filter(pk=analyzer.pk).update(last_seen=timezone.now())
    return msg, header


def by_token(pk: int, token: str) -> Analyzer:
    a = Analyzer.objects.filter(pk=pk).first()
    if a is None or not hmac.compare_digest(a.token, token or ""):
        raise ValidationError({"analyzer": "Automate inconnu."})
    return a


# ── screen ───────────────────────────────────────────────────────────────────────────────────────────────────
def _get(actor, entity_id: int, pk: int, perm: str = MANAGE) -> Analyzer:
    ensure_perm(actor, perm, entity_id=entity_id)
    a = Analyzer.objects.filter(pk=pk, entity_id=entity_id).first()
    if a is None:
        raise ValidationError({"analyzer": "Automate introuvable."})
    return a


def save(actor, entity_id: int, data: dict) -> Analyzer:
    ensure_perm(actor, MANAGE, entity_id=entity_id)
    a = _get(actor, entity_id, int(data["id"])) if data.get("id") else Analyzer(entity_id=entity_id, created_by=actor)
    a.name = str(data.get("name", a.name)).strip()[:120]
    if not a.name:
        raise ValidationError({"name": "Donnez un nom à l'automate."})
    a.protocol = data.get("protocol", a.protocol)
    if a.protocol not in ("hl7", "astm"):
        raise ValidationError({"protocol": "HL7 ou ASTM."})
    if "codes" in data:
        mapping = {}
        for line in str(data["codes"]).replace(",", "\n").splitlines():
            if "=" in line:
                k, v = (x.strip() for x in line.split("=", 1))
                if k and v:
                    mapping[k[:40]] = v[:40]
        unknown = set(mapping.values()) - set(LabTest.objects.filter(entity_id=entity_id).values_list("code",
                                                                                                         flat=True))
        if unknown:
            raise ValidationError({"codes": "Codes absents du catalogue : " + ", ".join(sorted(unknown)) + "."})
        a.code_map = mapping
    if "active" in data:
        a.active = str(data["active"]).lower() in ("1", "true", "on", "yes")
    a.save()
    audit.log(actor=actor, action="laboratory_analyzers.saved", obj=a,
              data={"analyzer": a.pk, "name": a.name, "protocol": a.protocol})
    return a


def new_token(actor, entity_id: int, pk: int) -> Analyzer:
    from .models import new_token as make
    a = _get(actor, entity_id, pk)
    a.token = make()
    a.save(update_fields=["token"])
    return a


def paste(actor, entity_id: int, pk: int, text: str) -> AnalyzerMessage:
    a = _get(actor, entity_id, pk, ENTER)
    return ingest(a, text, channel="screen")[0]


def demo_message(a: Analyzer) -> str:
    """An ORU^R01 for every collected request still waiting for results, with plausible values."""
    reverse = {v: k for k, v in a.code_map.items()}
    now = timezone.now().strftime("%Y%m%d%H%M%S")
    segs = [f"MSH|^~\\&|DEMO|{a.name[:20]}|OMNI|LAB|{now}||ORU^R01|D{now}|P|2.5"]
    reqs = LabRequest.objects.filter(entity_id=a.entity_id, status="collected").order_by("pk")[:5]
    for req in reqs:
        empty = list(req.results.select_related("test").filter(value=None, text_value=""))
        if empty:
            segs.append(f"OBR|1|{req.number}|{req.number}")
        for i, r in enumerate(empty, 1):
            t = r.test
            if t.ref_text:
                value, kind = t.ref_text, "ST"
            elif t.ref_low is not None and t.ref_high is not None:
                span = t.ref_high - t.ref_low
                value, kind = f"{t.ref_low + span * Decimal(str(random.uniform(0.1, 1.3))):.2f}", "NM"
            else:
                value, kind = f"{random.uniform(1, 10):.2f}", "NM"
            segs.append(f"OBX|{i}|{kind}|{reverse.get(t.code, t.code)}^{t.name[:30]}||{value}|{t.unit}|||||F")
    if len(segs) == 1:
        raise ValidationError({"demo": "Aucune demande « prélevée » n'attend de résultats."})
    return "\r".join(segs) + "\r"


def demo(actor, entity_id: int, pk: int) -> AnalyzerMessage:
    a = _get(actor, entity_id, pk, ENTER)
    if not CONNECTOR.provider(entity_id).demo:
        raise ValidationError({"demo": "La simulation n'existe qu'avec le fournisseur de démonstration."})
    return ingest(a, demo_message(a), channel="demo")[0]


def _msg(m: AnalyzerMessage) -> dict:
    return {"id": m.pk, "analyzer": m.analyzer.name, "channel": m.channel, "status": m.status,
            "status_label": m.get_status_display(), "samples": m.samples, "filled": m.filled,
            "problems": m.problems[:10], "received_at": m.received_at.isoformat()}


def overview(actor, entity_id: int) -> dict:
    ensure_perm(actor, VIEW, entity_id=entity_id)
    from omni.core.permissions import has_perm
    manager = actor.is_superuser or has_perm(actor, MANAGE, entity_id=entity_id)
    analyzers = Analyzer.objects.filter(entity_id=entity_id)
    waiting = LabRequest.objects.filter(entity_id=entity_id, status="collected").select_related("patient")[:30]
    return {
        "provider": CONNECTOR.provider(entity_id).code, "manager": manager,
        "analyzers": [{"id": a.pk, "name": a.name, "protocol": a.protocol, "active": a.active,
                       "codes": "\n".join(f"{k} = {v}" for k, v in a.code_map.items()),
                       "last_seen": a.last_seen.isoformat() if a.last_seen else None,
                       "inbox": f"/api/v1/laboratory_analyzers/inbox/{a.pk}" if manager else None,
                       "token": a.token if manager else None} for a in analyzers],
        "messages": [_msg(m) for m in AnalyzerMessage.objects.filter(entity_id=entity_id)
                     .select_related("analyzer")[:30]],
        "waiting": [{"id": r.pk, "number": r.number, "patient": str(r.patient),
                     "missing": sum(1 for x in r.results.all() if not x.has_result),
                     "tests": r.results.count()} for r in waiting],
    }


def register() -> None:
    conn.register(CONNECTOR)
