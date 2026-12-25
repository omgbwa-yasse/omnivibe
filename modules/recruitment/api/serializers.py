"""Plain dict serialisers of module 34 (read side of the API)."""
from __future__ import annotations

from .. import models as m


def _id(v):
    return str(v) if v else None


def _user(u):
    return (u.get_full_name() or u.username) if u else None


def ref(x) -> dict:
    out = {"id": str(x.pk), "code": x.code, "name": x.name, "is_active": x.is_active, "is_system": x.is_system}
    for f in ("replacement", "side", "subject", "body", "description", "unit_cost"):
        if hasattr(x, f):
            out[f] = getattr(x, f)
    return out


def pipeline(t: m.PipelineTemplate) -> dict:
    return {**ref(t), "stages": [{"name": s.name, "role": s.role} for s in t.stages.all()]}


def scorecard(c: m.Scorecard) -> dict:
    return {**ref(c), "criteria": [{"id": str(x.pk), "label": x.label, "description": x.description,
                                    "weight": x.weight} for x in c.criteria.all()]}


def requisition(r: m.Requisition) -> dict:
    return {"id": str(r.pk), "number": r.number, "status": r.status, "status_label": r.get_status_display(),
            "job_id": str(r.job_id), "job": r.job.name, "unit_id": r.unit_id, "unit": r.unit.name,
            "headcount": r.headcount, "reason_id": str(r.reason_id), "reason": r.reason.name,
            "replaced_employee_id": _id(r.replaced_employee_id), "contract_kind": r.contract_kind,
            "salary": r.salary, "currency": r.currency, "wanted_on": r.wanted_on, "out_of_plan": r.out_of_plan,
            "justification": r.justification, "requested_by": _user(r.requested_by),
            "requested_by_id": r.requested_by_id, "validated_by": _user(r.validated_by),
            "decided_by": _user(r.decided_by), "decision_note": r.decision_note, "created_at": r.created_at}


def stage(s: m.OpeningStage) -> dict:
    return {"id": str(s.pk), "name": s.name, "role": s.role, "order": s.order}


def opening(o: m.Opening, counts: bool = False) -> dict:
    out = {"id": str(o.pk), "number": o.number, "status": o.status, "status_label": o.get_status_display(),
           "title": o.title, "job_id": str(o.job_id), "job": o.job.name, "unit_id": o.unit_id, "unit": o.unit.name,
           "requisition_id": _id(o.requisition_id), "contract_kind": o.contract_kind, "location": o.location,
           "description": o.description, "profile": o.profile, "salary_shown": o.salary_shown,
           "deadline": o.deadline, "headcount": o.headcount, "internal": o.internal,
           "recruiter_id": o.recruiter_id, "recruiter": _user(o.recruiter), "scorecard_id": _id(o.scorecard_id),
           "panel": [{"id": u.pk, "name": _user(u)} for u in o.panel.all()], "published_at": o.published_at}
    if counts:
        out["open_applications"] = o.applications.filter(status="open").count()
        out["hired"] = o.applications.filter(status="hired").count()
    return out


def candidate(c: m.Candidate, full: bool = False) -> dict:
    out = {"id": str(c.pk), "name": c.full_name, "last_name": c.last_name, "first_names": c.first_names,
           "email": c.email, "phone": c.phone, "city": c.city, "tags": c.tags, "internal": bool(c.employee_id),
           "anonymized": bool(c.anonymized_at), "last_activity_at": c.last_activity_at}
    if full:
        out["notes"] = c.notes
        out["documents"] = [{"id": str(d.pk), "kind": d.kind, "name": d.name, "size": d.size,
                             "created_at": d.created_at} for d in c.documents.all()]
        out["consents"] = [{"scope": x.scope, "given_on": x.given_on, "origin": x.origin, "months": x.months}
                           for x in c.consents.all()]
        out["applications"] = [application(a) for a in c.applications.select_related("opening", "stage", "source")]
        out["pools"] = [p.pool.name for p in c.pools.select_related("pool")]
        out["messages"] = [message(x) for x in c.messages.all()[:50]]
    return out


def application(a: m.Application) -> dict:
    return {"id": str(a.pk), "candidate_id": str(a.candidate_id), "candidate": a.candidate.full_name,
            "opening_id": str(a.opening_id), "opening": a.opening.title, "opening_number": a.opening.number,
            "stage_id": str(a.stage_id), "stage": a.stage.name, "stage_role": a.stage.role, "status": a.status,
            "status_label": a.get_status_display(), "source": a.source.name if a.source_id else None,
            "internal": a.internal, "rejection_reason": a.rejection_reason.name if a.rejection_reason_id else None,
            "created_at": a.created_at, "moved_at": a.moved_at, "employee_id": _id(a.employee_id)}


def message(x: m.CandidateMessage) -> dict:
    return {"id": str(x.pk), "subject": x.subject, "body": x.body, "status": x.status, "created_at": x.created_at}


def interview(i: m.Interview) -> dict:
    return {"id": str(i.pk), "starts_at": i.starts_at, "minutes": i.minutes, "mode": i.mode, "place": i.place,
            "status": i.status, "status_label": i.get_status_display(), "report": i.report,
            "panel": [_user(p.user) for p in i.panelists.select_related("user")]}


def evaluation(e: m.Evaluation, with_scores: bool = True) -> dict:
    out = {"id": str(e.pk), "evaluator": _user(e.evaluator), "evaluator_id": e.evaluator_id,
           "recommendation": e.recommendation, "comment": e.comment, "overall": e.overall,
           "submitted_at": e.submitted_at}
    if with_scores:
        out["scores"] = {str(s.criterion_id): s.score for s in e.scores.all()}
    return out


def offer(o: m.JobOffer) -> dict:
    return {"id": str(o.pk), "status": o.status, "status_label": o.get_status_display(), "salary": o.salary,
            "currency": o.currency, "start_on": o.start_on, "contract_type_code": o.contract_type_code,
            "ends_on": o.ends_on, "probation_months": o.probation_months, "benefits": o.benefits,
            "respond_by": o.respond_by, "needs_approval": o.needs_approval, "approved_by": _user(o.approved_by),
            "created_by_id": o.created_by_id, "note": o.note, "sent_at": o.sent_at}
