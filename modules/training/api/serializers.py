"""Plain dict serialisers of module 129 (read side of the API)."""
from __future__ import annotations

from .. import models as m


def _id(v):
    return str(v) if v else None


def skill(x: m.Skill) -> dict:
    return {"id": str(x.pk), "code": x.code, "name": x.name, "family_id": str(x.family_id),
            "family": x.family.name, "description": x.description, "external_uri": x.external_uri,
            "is_active": x.is_active}


def employee_skill(x: m.EmployeeSkill) -> dict:
    return {"skill_id": str(x.skill_id), "skill": x.skill.name, "family": x.skill.family.name, "level": x.level,
            "assessed_on": x.assessed_on}


def assessment(a: m.SkillAssessment) -> dict:
    return {"id": str(a.pk), "employee_id": str(a.employee_id), "employee": a.employee.full_name,
            "skill_id": str(a.skill_id), "skill": a.skill.name, "level": a.level, "source": a.source,
            "status": a.status, "assessed_on": a.assessed_on, "comment": a.comment}


def provider(p: m.Provider) -> dict:
    return {"id": str(p.pk), "code": p.code, "name": p.name, "contact": p.contact,
            "accreditation_number": p.accreditation_number, "accreditation_until": p.accreditation_until,
            "is_active": p.is_active}


def course(c: m.Course) -> dict:
    return {"id": str(c.pk), "code": c.code, "name": c.name, "category_id": _id(c.category_id),
            "category": c.category.name if c.category_id else None, "internal": c.internal,
            "provider_id": _id(c.provider_id), "provider": c.provider.name if c.provider_id else None,
            "modality": c.modality, "hours": c.hours, "objectives": c.objectives, "program": c.program,
            "prerequisites": c.prerequisites, "audience": c.audience, "cost_per_participant": c.cost_per_participant,
            "attendance_threshold": c.attendance_threshold, "pass_mark": c.pass_mark,
            "qualification_type_id": _id(c.qualification_type_id),
            "qualification_type": c.qualification_type.name if c.qualification_type_id else None,
            "reaction_form_id": _id(c.reaction_form_id), "visible": c.visible, "is_active": c.is_active,
            "skills": [{"skill_id": str(t.skill_id), "skill": t.skill.name, "level": t.level}
                       for t in c.skill_targets.all()]}


def qtype(t: m.QualificationType) -> dict:
    return {"id": str(t.pk), "code": t.code, "name": t.name, "validity_months": t.validity_months,
            "notice_days": t.notice_days, "recycling_course_id": _id(t.recycling_course_id), "blocking": t.blocking,
            "source": t.source, "verify": t.verify, "is_active": t.is_active, "is_system": t.is_system,
            "job_ids": [str(j.pk) for j in t.required_for_jobs.all()]}


def qualification(q: m.Qualification, with_employee: bool = False) -> dict:
    out = {"id": str(q.pk), "code": q.qtype.code, "name": q.qtype.name, "obtained_on": q.obtained_on,
           "expires_on": q.expires_on, "status": q.status, "proof": q.proof, "revoked_reason": q.revoked_reason}
    if with_employee:
        out.update(employee_id=str(q.employee_id), employee=q.employee.full_name, number=q.employee.number)
    return out


def need(n: m.TrainingNeed, with_employee: bool = False) -> dict:
    out = {"id": str(n.pk), "course_id": _id(n.course_id), "course": n.course.name if n.course_id else None,
           "skill": n.skill.name if n.skill_id else None, "target_level": n.target_level,
           "qualification": n.qualification_type.name if n.qualification_type_id else None,
           "origin": n.origin, "status": n.status, "priority": n.priority, "reason": n.reason,
           "decision_note": n.decision_note, "created_at": n.created_at}
    if with_employee:
        out.update(employee_id=str(n.employee_id), employee=n.employee.full_name)
    return out


def plan(p: m.TrainingPlan) -> dict:
    return {"id": str(p.pk), "year": p.year, "status": p.status, "budget": p.budget}


def session(x: m.Session) -> dict:
    return {"id": str(x.pk), "number": x.number, "course_id": str(x.course_id), "course_name": x.course.name,
            "starts_on": x.starts_on, "ends_on": x.ends_on, "place": x.place, "capacity_min": x.capacity_min,
            "capacity_max": x.capacity_max, "status": x.status,
            "registered": x.enrollments.filter(status="registered").count(),
            "waitlisted": x.enrollments.filter(status="waitlisted").count()}


def enrollment(en: m.Enrollment, with_session: bool = False) -> dict:
    cert = getattr(en, "certificate", None) if en.status == "passed" else None
    out = {"id": str(en.pk), "employee_id": str(en.employee_id), "employee": en.employee.full_name,
           "number": en.employee.number, "status": en.status, "attendance_rate": en.attendance_rate,
           "score": en.score, "hours": en.hours,
           "certificate": {"id": str(cert.pk), "number": cert.number} if cert else None}
    if with_session:
        out["session"] = session(en.session)
    return out


def evaluation(ev: m.Evaluation) -> dict:
    en = ev.enrollment
    return {"id": str(ev.pk), "kind": ev.kind, "due_on": ev.due_on, "course": en.session.course.name,
            "employee": en.employee.full_name, "submitted_at": ev.submitted_at, "average": ev.average}


def dev_plan(p: m.DevelopmentPlan) -> dict:
    return {"id": str(p.pk), "title": p.title, "starts_on": p.starts_on, "ends_on": p.ends_on, "status": p.status,
            "actions": [{"id": str(a.pk), "kind": a.kind, "label": a.label, "due_on": a.due_on, "status": a.status,
                         "target_level": a.target_level} for a in p.actions.all()]}


def ics(x: m.Session) -> bytes:
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Omni//Training//FR"]
    for sl in x.slots.all():
        start, end = ("080000", "120000") if sl.part == "am" else ("133000", "170000")
        d = sl.date.strftime("%Y%m%d")
        lines += ["BEGIN:VEVENT", f"UID:{x.pk}-{d}-{sl.part}@omni", f"DTSTART:{d}T{start}", f"DTEND:{d}T{end}",
                  f"SUMMARY:{x.course.name} ({x.number})", f"LOCATION:{x.place}", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return ("\r\n".join(lines) + "\r\n").encode()
