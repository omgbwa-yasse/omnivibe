"""Portal: sign-in by one-time code, then what concerns the contact in every installed application."""
from __future__ import annotations

import datetime as dt
import hashlib
import logging
import re
import secrets

from django.apps import apps
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import models
from django.utils import timezone

from omni.core import audit
from omni.core.activation import is_enabled
from omni.core.models import Entity
from omni.core.settings import get_setting

from .billing import online_payment, payment_for
from .models import PortalCode, PortalSession

NAME = "portal"
MAX_CODES_PER_HOUR = 5
MAX_ATTEMPTS = 5
ROWS_PER_KIND = 50
logger = logging.getLogger("omni.portal")

# Applications whose records never go to the portal: internal tools, people's accounts, private exchanges.
HIDDEN_APPS = {"contacts", "users", "audit", "chat", "webmail", "workplaces", "ai_assistant", "ai_gateway",
               "ai_shell", "internal_audit", "hr", "payroll", "notifications", "search", "backups", "portal",
               "dashboards", "analytic", "accounting", "privacy"}
HIDDEN_FIELDS = re.compile(r"password|secret|token|key|note|comment|internal|cost|margin|diagnos|medical", re.I)
STATUS = ("status", "state", "stage")
DATES = ("date", "due_date", "starts_on", "start_date", "issued_on", "scheduled_at", "starts_at", "created_at")
AMOUNTS = ("amount", "total", "total_amount", "amount_due", "balance", "price", "rent")

# Add-ons add their own sections: fn(contact) -> list[dict(module, kind, title, rows)].
SECTIONS: list = []
# Record kinds an add-on shows better itself (its section replaces the generic list).
HIDDEN_KINDS: set[str] = set()
# Extra filters per record kind (e.g. no draft invoice on the portal).
FILTERS: dict = {"omni_sales.salesdocument": models.Q(state__in=["posted", "accepted", "partial", "paid"])}


def conf(key: str, entity_id: int):
    return get_setting(NAME, key, entity=entity_id)


def _hash(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def _entity(entity_id: int) -> Entity:
    e = Entity.objects.filter(pk=entity_id).first()
    if e is None or not is_enabled(NAME, e.pk) or not conf("enabled", e.pk):
        raise ValidationError({"entity": ["Portail indisponible."]})
    return e


def _contacts(entity_id: int, ident: str):
    from modules.contacts.models.contact import Contact
    qs = Contact.objects.filter(entity_id=entity_id, archived_at__isnull=True, merged_into__isnull=True)
    if "@" in ident:
        return qs.filter(email__iexact=ident)
    digits = re.sub(r"\D", "", ident)
    if len(digits) < 8:
        return qs.none()
    return qs.filter(phone_digits__endswith=digits[-9:])


def _deliver(entity_id: int, ident: str, code: str, entity_name: str) -> None:
    text = f"{entity_name} : votre code de connexion au portail est {code}. Ne le communiquez à personne."
    if "@" in ident:
        send_mail(subject=f"Code de connexion — {entity_name}", message=text, from_email=None,
                  recipient_list=[ident], fail_silently=True)
    elif is_enabled("notifications_sms_whatsapp", entity_id) and apps.is_installed(
            "addons.notifications_sms_whatsapp"):
        from addons.notifications_sms_whatsapp import services as sms
        try:
            sms.send(entity_id=entity_id, phone=ident, body=text, source="portal")
        except ValidationError:
            logger.warning("portal code not sent: invalid number")
    else:
        logger.warning("portal code for a phone number, but the SMS add-on is not installed")


def request_code(*, entity_id: int, ident: str) -> None:
    """Always answers the same way, known contact or not: the portal never reveals who is a contact."""
    e = _entity(entity_id)
    ident = (ident or "").strip().lower()
    if not ident:
        raise ValidationError({"ident": ["Indiquez votre adresse électronique ou votre numéro."]})
    contact = _contacts(e.pk, ident).first()
    if contact is None:
        return
    hour = timezone.now() - dt.timedelta(hours=1)
    if PortalCode.objects.filter(contact=contact, created_at__gte=hour).count() >= MAX_CODES_PER_HOUR:
        return
    code = f"{secrets.randbelow(10**6):06d}"
    PortalCode.objects.create(entity=e, contact=contact, ident=ident, code_hash=_hash(f"{contact.pk}:{code}"),
                              expires_at=timezone.now() + dt.timedelta(minutes=int(conf("code_minutes", e.pk))))
    _deliver(e.pk, ident, code, e.name)


def verify(*, entity_id: int, ident: str, code: str, ip: str = "") -> str:
    """Returns a new session key (kept by the browser only) when the code is right and still valid."""
    e = _entity(entity_id)
    ident = (ident or "").strip().lower()
    wrong = ValidationError({"code": ["Code incorrect ou expiré."]})
    pc = (PortalCode.objects.filter(entity=e, ident=ident, used_at__isnull=True, expires_at__gt=timezone.now())
          .select_related("contact").order_by("-created_at").first())
    if pc is None or pc.attempts >= MAX_ATTEMPTS:
        raise wrong
    digits = re.sub(r"\D", "", code or "")
    if not secrets.compare_digest(pc.code_hash, _hash(f"{pc.contact_id}:{digits}")):
        PortalCode.objects.filter(pk=pc.pk).update(attempts=models.F("attempts") + 1)
        raise wrong
    pc.used_at = timezone.now()
    pc.save(update_fields=["used_at"])
    raw = secrets.token_urlsafe(32)
    PortalSession.objects.create(entity=e, contact=pc.contact, key_hash=_hash(raw), ip=ip[:45],
                                 expires_at=timezone.now() + dt.timedelta(days=int(conf("session_days", e.pk))))
    audit.log(actor=None, action="portal.login", obj=pc.contact, data={"ip": ip[:45]}, entity_id=e.pk)
    return raw


def session(raw: str, entity_id: int) -> PortalSession | None:
    if not raw:
        return None
    s = (PortalSession.objects.select_related("contact", "entity")
         .filter(key_hash=_hash(raw), entity_id=entity_id, expires_at__gt=timezone.now()).first())
    if s is None or s.contact.archived_at or not is_enabled(NAME, entity_id) or not conf("enabled", entity_id):
        return None
    if not s.last_seen_at or timezone.now() - s.last_seen_at > dt.timedelta(minutes=5):
        PortalSession.objects.filter(pk=s.pk).update(last_seen_at=timezone.now())
    return s


def logout(raw: str) -> None:
    PortalSession.objects.filter(key_hash=_hash(raw)).delete()


def purge() -> int:
    from .shop import expire_old
    expire_old()
    now = timezone.now()
    n = PortalCode.objects.filter(expires_at__lt=now - dt.timedelta(days=1)).delete()[0]
    return n + PortalSession.objects.filter(expires_at__lt=now).delete()[0]


# ── What the contact sees ───────────────────────────────────────────────────────────────────────

def _module_of(model) -> str:
    label = model._meta.app_label
    return label[5:] if label.startswith("omni_") else label


def contact_links():
    """(model, field name) for every model pointing at a contact, in the applications shown on the portal."""
    from modules.contacts.models.contact import Contact
    out = []
    for model in apps.get_models():
        if _module_of(model) in HIDDEN_APPS or model._meta.abstract:
            continue
        for f in model._meta.concrete_fields:
            if isinstance(f, models.ForeignKey) and f.related_model is Contact and not HIDDEN_FIELDS.search(f.name):
                out.append((model, f.name))
    return out


def _pick(obj, names) -> tuple[str, object] | None:
    fields = {f.name: f for f in obj._meta.concrete_fields}
    for n in names:
        if n in fields and getattr(obj, n, None) not in (None, ""):
            return n, getattr(obj, n)
    return None


def _row(obj) -> dict:
    ref = str(obj)[:160]
    named = _pick(obj, ("label", "title", "subject", "name"))
    title = str(named[1])[:160] if named else ref
    row = {"id": str(obj.pk), "title": title, "ref": ref if ref != title else "", "status": "", "date": None,
           "amount": None, "files": []}
    st = _pick(obj, STATUS)
    if st:
        display = getattr(obj, f"get_{st[0]}_display", None)
        row["status"] = str(display() if display else st[1])
    d = _pick(obj, DATES)
    if d:
        row["date"] = d[1].isoformat() if hasattr(d[1], "isoformat") else str(d[1])
    a = _pick(obj, AMOUNTS)
    if a and isinstance(obj._meta.get_field(a[0]), models.DecimalField):
        row["amount"] = str(a[1])
    for f in obj._meta.concrete_fields:
        if isinstance(f, models.FileField) and getattr(obj, f.name) and not HIDDEN_FIELDS.search(f.name):
            name = getattr(obj, f.name).name.rsplit("/", 1)[-1]
            row["files"].append({"field": f.name, "name": name})
    return row


def _pay_flags(rows: list[dict], model, objs: list) -> None:
    from .billing import payable
    kind = model._meta.label_lower
    for row, obj in zip(rows, objs, strict=True):
        due = payable(kind, obj)
        if due is not None:
            row["pay"], row["due"] = True, str(due)


def overview(contact) -> dict:
    sections = []
    entity_id = contact.entity_id
    for model, field in contact_links():
        module = _module_of(model)
        if not is_enabled(module, entity_id):
            continue
        if model._meta.label_lower in HIDDEN_KINDS:
            continue
        qs = model._default_manager.filter(**{field: contact})
        if model._meta.label_lower in FILTERS:
            qs = qs.filter(FILTERS[model._meta.label_lower])
        if any(f.name == "entity" for f in model._meta.concrete_fields):
            qs = qs.filter(entity_id=entity_id)
        if any(f.name == "archived_at" for f in model._meta.concrete_fields):
            qs = qs.filter(archived_at__isnull=True)
        objs = list(qs.order_by("-pk")[:ROWS_PER_KIND])
        if not objs:
            continue
        rows = [_row(o) for o in objs]
        _pay_flags(rows, model, objs)
        sections.append({"module": module, "kind": model._meta.label_lower, "field": field,
                         "title": str(model._meta.verbose_name_plural), "rows": rows})
    for extra in SECTIONS:
        sections.extend(extra(contact))
    from .forms import FORMS, describe
    for sec in sections:
        sec["forms"] = [describe(FORMS[f], contact) for f in sec.get("forms", []) if f in FORMS
                        and (not FORMS[f].available or FORMS[f].available(contact))]
    # One kind of record in an application: the application's name is enough (no technical model name).
    per_module = {}
    for sec in sections:
        per_module[sec["module"]] = per_module.get(sec["module"], 0) + 1
    for sec in sections:
        if per_module[sec["module"]] == 1:
            sec["title"] = ""
    return {"contact": {"name": contact.name, "email": contact.email, "phone": contact.phone},
            "entity": {"id": entity_id, "name": contact.entity.name, "currency": contact.entity.currency},
            "welcome": str(conf("welcome", entity_id) or ""), "sections": sections,
            "can_pay": online_payment(entity_id)}


def owned(contact, kind: str, pk: str):
    """The record only if it really points at this contact (through one of the links the portal shows)."""
    for model, field in contact_links():
        if model._meta.label_lower == kind and is_enabled(_module_of(model), contact.entity_id):
            obj = model._default_manager.filter(pk=pk, **{field: contact}).first()
            if obj is not None:
                return obj
    raise ValidationError({"record": ["Introuvable."]})


def pay(contact, payment_id: str, kind: str = "omni_payments.payment") -> str:
    """Payment link for one of the contact's own payments or open invoices (add-on payments_mobile_money)."""
    if not online_payment(contact.entity_id):
        raise ValidationError({"payment": ["Le paiement en ligne n'est pas proposé."]})
    from addons.payments_mobile_money import services as mm
    payment = payment_for(contact, kind, owned(contact, kind, payment_id))
    return mm.web_url(mm.link_for_customer(payment))
