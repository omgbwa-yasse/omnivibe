"""Tenant section of the customer portal: leases, rent calls (payable online), incidents (reported online)."""
from __future__ import annotations

from django.core.exceptions import ValidationError

from omni.core import audit
from omni.core.activation import is_enabled
from omni.core.settings import get_setting

NAME = "rental_tenant_portal"
FORM = "rental_incident"
RENT = "omni_property_rental.rentcall"


def _on(entity_id: int) -> bool:
    return is_enabled(NAME, entity_id) and is_enabled("property_rental", entity_id)


def _leases(contact):
    from modules.property_rental.models import Lease
    return (Lease.objects.filter(entity_id=contact.entity_id, tenant=contact, status__in=["active", "notice"])
            .select_related("property"))


def section(contact) -> list[dict]:
    from addons.portal.billing import payable
    from modules.property_rental.models import Incident, RentCall
    if not _on(contact.entity_id):
        return []
    out = []
    for lease in _leases(contact):
        rows = []
        for call in RentCall.objects.filter(lease=lease).exclude(status="cancelled").order_by("-period_start")[:24]:
            due = payable(RENT, call)
            rows.append({"id": str(call.pk), "title": call.label or f"{call.get_kind_display()} "
                         f"{call.period_start:%m/%Y}", "ref": f"Quittance {call.receipt_number}"
                         if call.receipt_number else "", "status": call.get_status_display(),
                         "date": call.due_date.isoformat(), "amount": str(call.total), "files": [],
                         **({"pay": True, "due": str(due)} if due is not None else {})})
        for inc in Incident.objects.filter(lease=lease).order_by("-pk")[:10]:
            rows.append({"id": f"inc-{inc.pk}", "title": f"Incident : {inc.title}", "ref": "",
                         "status": inc.get_status_display(), "date": None, "amount": None, "files": []})
        out.append({"module": "property_rental", "kind": RENT, "title": f"Bail {lease.number} · {lease.property}",
                    "rows": rows, "forms": [FORM]})
    return out


# ── Pay a rent call ─────────────────────────────────────────────────────────────────────────────

def _due(call):
    return call.balance if call.status in ("due", "partial") else None


def _settle(call, p, robot) -> None:
    from modules.property_rental import services as rental
    rental.pay_rent(call, robot, {"amount": min(p.amount, call.balance), "method": "mobile_money",
                                  "reference": p.number or p.reference})


# ── Report an incident ──────────────────────────────────────────────────────────────────────────

def _choices(contact) -> dict:
    return {"lease": [{"value": str(x.pk), "label": f"{x.number} · {x.property}"} for x in _leases(contact)]}


def _available(contact) -> bool:
    return _on(contact.entity_id) and bool(get_setting(NAME, "incidents", entity=contact.entity_id))


def _report(contact, data: dict) -> str:
    from modules.property_rental import services as rental
    from modules.property_rental.models import Incident
    lease = _leases(contact).filter(pk=data["lease"]).first()
    if lease is None:
        raise ValidationError({"lease": ["Bail introuvable."]})
    inc = Incident(entity_id=lease.entity_id, property=lease.property, lease=lease, title=data["title"][:200],
                   description=data.get("description", ""), urgency=data.get("urgency") or "normal",
                   charged_to="owner")
    rental.validate_incident(inc)
    inc.save()
    audit.log(actor=None, action="portal.incident", obj=inc, entity_id=inc.entity_id,
              data={"contact": str(contact.pk)})
    return "Incident enregistré. Le gestionnaire vous recontactera."


def register() -> None:
    from django.db.models import Q

    from addons.portal import services as portal
    from addons.portal.billing import PAYABLES, Payable
    from addons.portal.forms import FORMS, PortalForm
    from modules.property_rental.models import RentCall
    # The invoice behind a rent call is paid through the call (it gives the receipt): not listed twice.
    kind = "omni_sales.salesdocument"
    portal.FILTERS[kind] = portal.FILTERS.get(kind, Q()) & ~Q(
        pk__in=RentCall.objects.filter(invoice__isnull=False).values("invoice"))
    PAYABLES[RENT] = Payable(source="portal_rent", due=_due, settle=_settle,
                             label=lambda c: c.label or f"Loyer {c.period_start:%m/%Y} — bail {c.lease.number}",
                             perms=("property_rental.collect_rentcall",))
    FORMS[FORM] = PortalForm(
        id=FORM, title="Signaler un incident", choices=_choices, submit=_report, available=_available,
        fields=[{"name": "lease", "label": "Logement", "type": "select", "required": True},
                {"name": "title", "label": "Quel est le problème ?", "type": "text", "required": True},
                {"name": "description", "label": "Détails", "type": "textarea"},
                {"name": "urgency", "label": "Urgence", "type": "select", "options": [
                    {"value": "low", "label": "Peut attendre"}, {"value": "normal", "label": "Normale"},
                    {"value": "high", "label": "Urgent"}]}])
