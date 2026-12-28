"""E-learning for training.

RG01 — the course is published and of the same entity as the session.
RG02 — `enroll_all` enrolls on the course every registered employee of the session; the learner is the contact of the
       employee (found by work email, else created); nobody is enrolled twice.
RG03 — when the course is completed (event elearning.course_completed), the training enrollment is credited:
       hours of the link, attendance 100 %. The result (passed / failed) stays decided at the close of the session.
"""
from __future__ import annotations

from django.utils import timezone

from omni.sector import RuleError

from .models import Learner, Link


def _contact(employee):
    from modules.contacts.models import Contact
    name = f"{employee.first_names} {employee.last_name}".strip()
    qs = Contact.objects.filter(entity_id=employee.entity_id)
    found = qs.filter(email=employee.work_email).first() if employee.work_email else None
    return found or Contact.objects.create(entity_id=employee.entity_id, name=name, email=employee.work_email or "")


def enroll_all(link: Link, *, actor=None, **_):
    from modules.elearning.models import CourseEnrollment
    from modules.training.models import Enrollment
    course = link.course
    if course.state != "published" or course.entity_id != link.session.entity_id:
        raise RuleError("RG01", "Choose a published course of the same entity.")
    added = 0
    for en in Enrollment.objects.filter(session=link.session, status=Enrollment.Status.REGISTERED) \
            .select_related("employee"):
        if Learner.objects.filter(enrollment=en).exists():
            continue
        contact = _contact(en.employee)
        ce = CourseEnrollment.objects.filter(course=course, learner=contact).first() or \
            CourseEnrollment.objects.create(entity_id=course.entity_id, course=course, learner=contact,
                                            enrolled_at=timezone.now())
        Learner.objects.create(entity_id=link.entity_id, link=link, enrollment=en, course_enrollment=ce,
                               completed_at=ce.completed_at)
        added += 1
    link.save()
    return link


def on_completed(event, payload):
    learner = Learner.objects.filter(course_enrollment_id=payload.get("id")).select_related("link", "enrollment") \
        .first()
    if learner is None or learner.completed_at:
        return
    learner.completed_at = timezone.now()
    learner.save()
    en = learner.enrollment
    fields = ["updated_at"]
    if hasattr(en, "attendance_rate"):
        en.attendance_rate = 100
        fields.append("attendance_rate")
    if hasattr(en, "hours") and learner.link.hours:
        en.hours = learner.link.hours
        fields.append("hours")
    en.save(update_fields=fields)
