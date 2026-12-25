"""Terminal logs into punches of module 33."""
from __future__ import annotations

import datetime as dt
import hmac
import json
import re

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from addons.connectors import services as conn
from addons.connectors.services import Provider
from modules.attendance.models import Punch
from modules.attendance.services.punch import punch
from modules.hr.models import Employee
from omni.core.permissions import ensure_perm, has_perm
from omni.core.settings import get_setting

from .models import BadgeLink, Device, DeviceLog

NAME = "attendance_biometric"
VIEW, ADMIN = "attendance.view", "attendance.admin"
ZK_DIRECTION = {"0": "in", "1": "out", "4": "in", "5": "out"}
MAX_LINES = 5000


class Demo(Provider):
    code, label, demo = "demo", "Démonstration (passages de badge simulés)", True


class Live(Provider):
    code, label = "live", "Pointeuses (ZKTeco, Hikvision, fichiers)"

    def ping(self, entity_id: int) -> str:
        d = Device.objects.filter(entity_id=entity_id, active=True).exclude(last_seen=None).order_by("-last_seen")
        return f"Dernier contact : {d[0].name}." if d else "Aucune pointeuse ne s'est encore présentée."


CONNECTOR = conn.Connector(name=NAME, label="Pointeuses (badge, empreinte, visage)", perm=VIEW,
                           providers={"demo": Demo(), "live": Live()}, href="/attendance/devices")


def employee_of(entity_id: int, pin: str) -> Employee | None:
    link = BadgeLink.objects.filter(entity_id=entity_id, pin=pin).select_related("employee").first()
    if link:
        return link.employee
    return Employee.objects.filter(entity_id=entity_id, number=pin).first()


def _aware(at: dt.datetime) -> dt.datetime:
    return timezone.make_aware(at) if timezone.is_naive(at) else at


def record(device: Device, pin: str, at: dt.datetime, state: str = "") -> DeviceLog:
    """One log: kept once (device, badge, time), then turned into a punch when the badge is known."""
    at = _aware(at)
    pin = pin.strip()[:40]
    if DeviceLog.objects.filter(device=device, pin=pin, at=at).exists():
        return DeviceLog(device=device, pin=pin, at=at, status="duplicate")
    log = DeviceLog(device=device, entity_id=device.entity_id, pin=pin, at=at, state=state[:4])
    emp = employee_of(device.entity_id, pin)
    if emp is None:
        log.status, log.detail = "unknown", "Aucun salarié n'a ce badge."
    else:
        log.employee = emp
        direction = ""
        if get_setting(NAME, "direction", entity=device.entity_id) == "device":
            direction = ZK_DIRECTION.get(state, "")
        try:
            with transaction.atomic():
                p = punch(actor=None, employee=emp, at=at, direction=direction, source=Punch.Source.DEVICE,
                          note=f"Pointeuse {device.name}", system=True)
        except ValidationError as e:
            log.status = "refused"
            log.detail = " ".join(m for v in getattr(e, "message_dict", {"": e.messages}).values() for m in v)[:300]
        except Exception as e:  # noqa: BLE001 - a closed period or any rule: the log stays, with the reason
            log.status, log.detail = "refused", str(e)[:300]
        else:
            log.punch = p
            log.status = "ok" if p else "duplicate"
            if p is None:
                log.detail = "Pointage déjà présent à quelques minutes près."
    try:
        with transaction.atomic():
            log.save()
    except IntegrityError:
        log.status = "duplicate"
    return log


LINE = re.compile(r"^\s*(?P<pin>[\w.-]{1,40})[\t,;]+\s*(?P<at>\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(:\d{2})?)"
                  r"(?:[\t,;]+\s*(?P<state>\d+))?")


def parse_lines(text: str) -> list[tuple[str, dt.datetime, str]]:
    """ATTLOG / attlog.dat lines: badge, date-time, then the status code; CSV with ; or , also read."""
    out = []
    for line in text.splitlines()[:MAX_LINES]:
        m = LINE.match(line)
        if not m:
            continue
        raw = m["at"].replace("T", " ")
        fmt = "%Y-%m-%d %H:%M:%S" if raw.count(":") == 2 else "%Y-%m-%d %H:%M"
        try:
            out.append((m["pin"], dt.datetime.strptime(raw, fmt), m["state"] or ""))
        except ValueError:
            continue
    return out


def ingest(device: Device, text: str, *, channel: str) -> dict:
    rows = parse_lines(text)
    counts: dict[str, int] = {}
    with conn.call(NAME, device.entity_id, f"pointages ({channel})", provider=device.brand, direction="in") as n:
        for pin, at, state in rows:
            log = record(device, pin, at, state)
            counts[log.status] = counts.get(log.status, 0) + 1
        n["detail"] = f"{len(rows)} ligne(s) : " + ", ".join(f"{k} {v}" for k, v in counts.items())
    Device.objects.filter(pk=device.pk).update(last_seen=timezone.now())
    return {"lines": len(rows), **counts}


# ── ZKTeco ADMS (« iclock ») ─────────────────────────────────────────────────────────────────────────────────
def zk_device(serial: str) -> Device:
    d = Device.objects.filter(serial=serial[:60], brand="zkteco", active=True).first() if serial else None
    if d is None:
        raise ValidationError({"device": "Pointeuse inconnue."})
    return d


def zk_options(d: Device) -> str:
    Device.objects.filter(pk=d.pk).update(last_seen=timezone.now())
    return "\r\n".join([f"GET OPTION FROM: {d.serial}", "ATTLOGStamp=None", "OPERLOGStamp=9999",
                        "ATTPHOTOStamp=None", "ErrorDelay=30", "Delay=10", "TransTimes=00:00;14:05",
                        "TransInterval=1", "TransFlag=TransData AttLog", "Realtime=1", "Encrypt=None", ""])


def zk_push(d: Device, table: str, body: str) -> str:
    if table.upper() != "ATTLOG":
        Device.objects.filter(pk=d.pk).update(last_seen=timezone.now())
        return "OK"
    r = ingest(d, body, channel="ADMS")
    return f"OK: {r['lines']}"


# ── Hikvision ISAPI event push ───────────────────────────────────────────────────────────────────────────────
def hik_device(token: str) -> Device:
    d = Device.objects.filter(token=token, brand="hikvision", active=True).first()
    if d is None or not hmac.compare_digest(d.token, token or ""):
        raise ValidationError({"device": "Pointeuse inconnue."})
    return d


def hik_event(d: Device, payload: str) -> dict:
    try:
        data = json.loads(payload)
    except ValueError:
        raise ValidationError({"event": "Événement illisible."}) from None
    ev = data.get("AccessControllerEvent") or {}
    pin = str(ev.get("employeeNoString") or ev.get("employeeNo") or "").strip()
    Device.objects.filter(pk=d.pk).update(last_seen=timezone.now())
    if not pin or data.get("eventType") not in (None, "AccessControllerEvent"):
        return {"ignored": True}                       # door, alarm and heartbeat events
    try:
        at = dt.datetime.fromisoformat(str(data.get("dateTime", "")))
    except ValueError:
        raise ValidationError({"event": "Date illisible."}) from None
    with conn.call(NAME, d.entity_id, "pointage (ISAPI)", provider="hikvision", direction="in") as n:
        log = record(d, pin, at, str(ev.get("attendanceStatus", "")))
        n["detail"] = f"badge {pin} : {log.status}"
    return {"status": log.status}


# ── screen ───────────────────────────────────────────────────────────────────────────────────────────────────
def _device(actor, entity_id: int, pk) -> Device:
    ensure_perm(actor, ADMIN, entity_id=entity_id)
    d = Device.objects.filter(pk=pk, entity_id=entity_id).first()
    if d is None:
        raise ValidationError({"device": "Pointeuse introuvable."})
    return d


def save_device(actor, entity_id: int, data: dict) -> Device:
    ensure_perm(actor, ADMIN, entity_id=entity_id)
    d = _device(actor, entity_id, data["id"]) if data.get("id") else Device(entity_id=entity_id)
    d.name = str(data.get("name", d.name)).strip()[:120]
    d.brand = data.get("brand", d.brand)
    d.serial = str(data.get("serial", d.serial)).strip()[:60]
    d.location = str(data.get("location", d.location)).strip()[:120]
    if not d.name or d.brand not in dict(Device.BRANDS):
        raise ValidationError({"name": "Nom et marque de la pointeuse attendus."})
    if d.brand == "zkteco" and not d.serial:
        raise ValidationError({"serial": "Le numéro de série (SN) identifie une pointeuse ZKTeco."})
    if d.serial and Device.objects.filter(serial=d.serial).exclude(pk=d.pk).exists():
        raise ValidationError({"serial": "Numéro de série déjà enregistré."})
    if "active" in data:
        d.active = str(data["active"]).lower() in ("1", "true", "on", "yes")
    d.save()
    return d


def link_badge(actor, entity_id: int, data: dict) -> BadgeLink | None:
    ensure_perm(actor, ADMIN, entity_id=entity_id)
    pin = str(data.get("pin", "")).strip()[:40]
    if not pin:
        raise ValidationError({"pin": "Numéro de badge attendu."})
    if not data.get("employee"):
        BadgeLink.objects.filter(entity_id=entity_id, pin=pin).delete()
        return None
    emp = Employee.objects.filter(pk=data["employee"], entity_id=entity_id).first()
    if emp is None:
        raise ValidationError({"employee": "Salarié introuvable."})
    link, _ = BadgeLink.objects.update_or_create(entity_id=entity_id, pin=pin, defaults={"employee": emp})
    return link


def import_file(actor, entity_id: int, pk, upload) -> dict:
    ensure_perm(actor, "attendance.import_data", entity_id=entity_id)
    d = Device.objects.filter(pk=pk, entity_id=entity_id).first()
    if d is None:
        raise ValidationError({"device": "Pointeuse introuvable."})
    if upload is None or upload.size > 5 * 1024 * 1024:
        raise ValidationError({"file": "Fichier manquant ou trop lourd (5 Mo)."})
    text = upload.read().decode("utf-8-sig", "replace")
    r = ingest(d, text, channel="fichier")
    if not r["lines"]:
        raise ValidationError({"file": "Aucune ligne « badge, date heure » reconnue."})
    return r


def simulate(actor, entity_id: int, pk, pin: str) -> DeviceLog:
    d = _device(actor, entity_id, pk)
    if not CONNECTOR.provider(entity_id).demo:
        raise ValidationError({"demo": "La simulation n'existe qu'avec le fournisseur de démonstration."})
    return record(d, str(pin), timezone.localtime().replace(microsecond=0), "")


def _log(x: DeviceLog) -> dict:
    return {"id": x.pk, "device": x.device.name, "pin": x.pin, "at": x.at.isoformat(), "status": x.status,
            "status_label": x.get_status_display(), "employee": str(x.employee) if x.employee_id else "",
            "detail": x.detail}


def overview(actor, entity_id: int) -> dict:
    ensure_perm(actor, VIEW, entity_id=entity_id)
    admin = actor.is_superuser or has_perm(actor, ADMIN, entity_id=entity_id)
    emps = Employee.objects.filter(entity_id=entity_id).exclude(status="draft").order_by("last_name")[:500]
    return {
        "provider": CONNECTOR.provider(entity_id).code, "admin": admin,
        "devices": [{"id": d.pk, "name": d.name, "brand": d.brand, "serial": d.serial, "location": d.location,
                     "active": d.active, "last_seen": d.last_seen.isoformat() if d.last_seen else None,
                     "push": (f"/api/v1/attendance_biometric/hikvision/{d.token}" if d.brand == "hikvision"
                              else "/iclock/cdata" if d.brand == "zkteco" else None) if admin else None}
                    for d in Device.objects.filter(entity_id=entity_id)],
        "badges": [{"pin": b.pin, "employee": b.employee_id, "name": str(b.employee)}
                   for b in BadgeLink.objects.filter(entity_id=entity_id).select_related("employee")] if admin else [],
        "employees": [{"id": str(e.pk), "name": str(e), "number": e.number} for e in emps] if admin else [],
        "unknown": sorted(set(DeviceLog.objects.filter(entity_id=entity_id, status="unknown")
                              .values_list("pin", flat=True)[:200]))[:30],
        "logs": [_log(x) for x in DeviceLog.objects.filter(entity_id=entity_id)
                 .select_related("device", "employee").order_by("-received_at")[:50]],
    }


def register() -> None:
    conn.register(CONNECTOR)
