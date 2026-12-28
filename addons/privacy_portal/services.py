"""Data-subject requests online (portal).

RG01 — a contact signed in on the portal files a request (access, rectification, erasure, restriction, portability,
       objection, consent withdrawal); the request is created by the native service of module privacy
       (legal deadline, numbering, events) in the name of the portal's technical account, channel "portal".
RG02 — the contact's identity is the portal sign-in (one-time code to their e-mail or phone): it is recorded as
       the verification method, the verification itself stays with the privacy officer.
RG03 — the contact sees only their own requests, with status, legal deadline and the answer once given.
RG04 — at most P01 open requests (default 3) per contact at a time.
"""
from __future__ import annotations

from django.core.exceptions import ValidationError

from omni.core import audit
from omni.core.activation import is_enabled
from omni.core.settings import get_setting

from .models import OnlineRequest

FORM = "privacy_request"
KIND = "omni_privacy.subjectrequest"
KINDS = [("access", "Obtenir une copie de mes données"), ("rectification", "Corriger mes données"),
         ("erasure", "Effacer mes données"), ("restriction", "Limiter l'utilisation de mes données"),
         ("portability", "Récupérer mes données dans un format réutilisable"),
         ("objection", "M'opposer à un traitement"), ("withdrawal", "Retirer mon consentement")]
OPEN = ("received", "in_progress")


def _on(entity_id: int) -> bool:
    return is_enabled("privacy_portal", entity_id)


def _max_open(entity_id: int) -> int:
    try:
        return int(get_setting("privacy_portal", "max_open", entity=entity_id) or 3)
    except Exception:  # noqa: BLE001
        return 3


def _mine(contact):
    return OnlineRequest.objects.filter(contact=contact).select_related("request")


def _choices(contact) -> dict:
    from modules.privacy.models import Processing
    procs = Processing.objects.filter(entity_id=contact.entity_id, status="active").order_by("name")
    return {"processing": [{"value": "", "label": "Je ne sais pas"}] +
            [{"value": str(p.pk), "label": p.name} for p in procs]}


def _submit(contact, data: dict) -> str:
    from addons.portal.billing import _robot
    from modules.privacy.services.requests import create_request
    if data.get("kind") not in dict(KINDS):
        raise ValidationError({"kind": ["Choisissez le type de demande."]})
    if _mine(contact).filter(request__status__in=OPEN).count() >= _max_open(contact.entity_id):
        raise ValidationError({"kind": ["Vous avez déjà des demandes en cours : attendez leur réponse."]})
    robot = _robot(contact.entity_id, ("privacy.manage",))
    procs = [int(data["processing"])] if str(data.get("processing") or "").isdigit() else []
    r = create_request(actor=robot, entity_id=contact.entity_id, kind=data["kind"], requester_name=contact.name,
                       requester_contact=contact.email or contact.phone or "", channel="portal",
                       description=data.get("description", ""), processing_ids=procs)
    r.identity_method = "Connexion au portail (code à usage unique)"
    r.save(update_fields=["identity_method"])
    OnlineRequest.objects.create(entity_id=contact.entity_id, contact=contact, request=r)
    audit.log(actor=None, action="portal.privacy_request", obj=r, entity_id=r.entity_id,
              data={"contact": str(contact.pk)})
    return f"Demande {r.number} enregistrée. Réponse au plus tard le {r.due_on:%d/%m/%Y}."


def section(contact) -> list[dict]:
    if not _on(contact.entity_id):
        return []
    rows = []
    for o in _mine(contact)[:20]:
        r = o.request
        rows.append({"id": str(r.pk), "title": f"{r.get_kind_display()} — {r.number}",
                     "ref": (r.response[:300] if r.status in ("answered", "closed") else
                             f"Réponse attendue au plus tard le {r.due_on:%d/%m/%Y}"),
                     "status": r.get_status_display(), "date": r.received_on.isoformat(), "amount": None, "files": []})
    return [{"module": "privacy", "kind": KIND, "title": "Mes données personnelles", "rows": rows, "forms": [FORM]}]


def register() -> None:
    from addons.portal import services as portal
    from addons.portal.forms import FORMS, PortalForm
    FORMS[FORM] = PortalForm(
        id=FORM, title="Faire une demande sur mes données", choices=_choices, submit=_submit,
        available=lambda c: _on(c.entity_id),
        fields=[{"name": "kind", "label": "Ma demande", "type": "select", "required": True,
                 "options": [{"value": k, "label": v} for k, v in KINDS]},
                {"name": "processing", "label": "Pour quel usage de mes données ?", "type": "select"},
                {"name": "description", "label": "Précisions", "type": "textarea"}])
    if section not in portal.SECTIONS:
        portal.SECTIONS.append(section)
    portal.HIDDEN_KINDS.add(KIND)
