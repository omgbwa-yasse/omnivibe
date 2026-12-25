"""Read shapes of module 125. Requests and breaches are only served to those who may see them (selectors)."""
from __future__ import annotations

from django.utils import timezone

from ..models import Breach, Processing, SubjectRequest
from ..selectors import breach_actions, latest_dpia, processing_actions, request_actions


def _name(u) -> str | None:
    return (u.get_full_name() or u.username) if u else None


def processing_row(p: Processing) -> dict:
    return {"id": str(p.id), "entity_id": p.entity_id, "number": p.number, "name": p.name,
            "legal_basis": p.legal_basis, "status": p.status, "unit_name": p.unit.name if p.unit_id else None,
            "owner_name": _name(p.owner), "next_review_on": p.next_review_on,
            "review_overdue": bool(p.next_review_on and p.next_review_on < timezone.localdate()),
            "sensitive": any(c.sensitive for c in p.data_categories.all()),
            "transfer": bool(p.transfer_countries.strip())}


def _dpia(a) -> dict | None:
    if a is None:
        return None
    return {"id": str(a.id), "version": a.version, "status": a.status, "necessity": a.necessity, "risks": a.risks,
            "measures": a.measures, "residual_risk": a.residual_risk, "prior_consultation": a.prior_consultation,
            "author": _name(a.author), "author_id": a.author_id, "reviewed_by": _name(a.reviewed_by),
            "reviewed_at": a.reviewed_at, "review_note": a.review_note}


def processing_detail(p: Processing, user) -> dict:
    return {**processing_row(p), "purpose": p.purpose, "legitimate_interest": p.legitimate_interest,
            "subjects": p.subjects, "recipients": p.recipients, "processors": p.processors,
            "transfer_countries": p.transfer_countries, "transfer_safeguard": p.transfer_safeguard,
            "retention": p.retention, "security_measures": p.security_measures, "unit_id": p.unit_id,
            "owner_id": p.owner_id, "dpia_required": p.dpia_required, "activated_on": p.activated_on,
            "retired_reason": p.retired_reason,
            "categories": [{"id": c.id, "label": c.label(), "sensitive": c.sensitive} for c in p.data_categories.all()],
            "dpia": _dpia(latest_dpia(p)),
            "validated_dpia": p.assessments.filter(status="validated").exists(),
            "allowed_actions": processing_actions(user, p)}


def request_row(r: SubjectRequest) -> dict:
    today = timezone.localdate()
    return {"id": str(r.id), "entity_id": r.entity_id, "number": r.number, "kind": r.kind,
            "requester_name": r.requester_name, "status": r.status, "received_on": r.received_on,
            "due_on": r.due_on, "handler": _name(r.handler), "answered_on": r.answered_on,
            "overdue": r.status in SubjectRequest.OPEN and r.due_on < today, "purged": r.purged}


def _notes(obj) -> list[dict]:
    return [{"id": str(n.id), "at": n.at, "author": _name(n.author), "text": n.text, "automatic": n.automatic}
            for n in obj.notes.select_related("author")[:200]]


def request_detail(r: SubjectRequest, user) -> dict:
    return {**request_row(r), "requester_contact": r.requester_contact, "channel": r.channel,
            "description": r.description, "extended_on": r.extended_on, "extension_reason": r.extension_reason,
            "identity_verified_at": r.identity_verified_at, "identity_verified_by": _name(r.identity_verified_by),
            "identity_method": r.identity_method, "handler_id": r.handler_id, "response": r.response,
            "rejection_reason": r.rejection_reason, "closed_on": r.closed_on,
            "identity_required": r.kind not in SubjectRequest.NO_IDENTITY,
            "processings": [{"id": str(p.id), "number": p.number, "name": p.name} for p in r.processings.all()],
            "notes": _notes(r), "allowed_actions": request_actions(user, r)}


def breach_row(b: Breach) -> dict:
    now = timezone.now()
    return {"id": str(b.id), "entity_id": b.entity_id, "number": b.number, "title": b.title, "status": b.status,
            "risk": b.risk, "discovered_at": b.discovered_at, "notify_deadline": b.notify_deadline,
            "authority_notified_at": b.authority_notified_at,
            "deadline_passed": b.authority_notified_at is None and b.notify_deadline < now
            and b.risk != Breach.Risk.NONE and b.status != Breach.Status.CLOSED,
            "hours_left": round((b.notify_deadline - now).total_seconds() / 3600, 1)}


def breach_detail(b: Breach, user) -> dict:
    return {**breach_row(b), "description": b.description, "declared_by": _name(b.declared_by),
            "nature": b.nature, "subjects_count": b.subjects_count, "consequences": b.consequences,
            "measures": b.measures, "authority_reference": b.authority_reference, "late_reason": b.late_reason,
            "subjects_notified_at": b.subjects_notified_at, "subjects_exemption": b.subjects_exemption,
            "closed_at": b.closed_at,
            "categories": [{"id": c.id, "label": c.label(), "sensitive": c.sensitive} for c in b.data_categories.all()],
            "processings": [{"id": str(p.id), "number": p.number, "name": p.name} for p in b.processings.all()],
            "notes": _notes(b), "allowed_actions": breach_actions(user, b)}
