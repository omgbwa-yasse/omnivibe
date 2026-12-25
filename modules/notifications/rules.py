"""Notification rules: bus event → recipients, title and link (docs/02-fonctionnalites.md § 2.5).

Rules read only the event payload and the core organisation structure: Notifications never imports
another module, so it works with any subset of modules loaded.
"""
from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from omni.core.models import Assignment


def unit_members(unit_id: int | None) -> set[int]:
    if not unit_id:
        return set()
    today = timezone.localdate()
    return set(Assignment.objects.filter(position__unit_id=unit_id, starts_on__lte=today, user__is_active=True)
               .filter(Q(ends_on__isnull=True) | Q(ends_on__gte=today)).values_list("user_id", flat=True))


@dataclass(frozen=True)
class Rule:
    code: str
    event: str
    recipients: Callable[[dict], Iterable[int]]
    title: Callable[[dict], str]
    link: Callable[[dict], str]
    object_type: str
    object_key: str
    applies: Callable[[dict], bool] = lambda p: True


def _ids(*values) -> set[int]:
    out: set[int] = set()
    for v in values:
        if isinstance(v, int):
            out.add(v)
        elif v:
            out.update(int(x) for x in v if x)
    return out


def _task_recipients(p: dict) -> set[int]:
    return _ids(p.get("assignee_id")) if p.get("assignee_id") else unit_members(p.get("unit_id"))


def _not_automatic(p: dict) -> bool:
    """A task created by the system from another object (add-on): its source already notified."""
    return not (p.get("source_type") and p.get("actor_id") is None)


def _rescheduled(p: dict) -> bool:
    return bool(p.get("rescheduled"))


RULES: list[Rule] = [
    Rule("mail_assigned", "mail.assigned", lambda p: unit_members(p.get("assigned_unit_id")),
         lambda p: _("Mail %(number)s assigned to your unit") % {"number": p.get("number", "")},
         lambda p: f"/mail/{p['mail_id']}", "correspondence.mail", "mail_id"),
    Rule("task_assigned", "task.assigned", _task_recipients,
         lambda p: str(_("A task has been assigned to you")),
         lambda p: f"/tasks/{p['task_id']}", "tasks.task", "task_id", applies=_not_automatic),
    Rule("task_assigned", "task.created", _task_recipients,
         lambda p: str(_("A task has been assigned to you")),
         lambda p: f"/tasks/{p['task_id']}", "tasks.task", "task_id",
         applies=lambda p: _not_automatic(p) and bool(p.get("assignee_id") or p.get("unit_id"))),
    Rule("calendar_invitation", "calendar.event_created", lambda p: _ids(p.get("participant_ids")),
         lambda p: str(_("You are invited to an event")),
         lambda p: f"/calendar/{p['event_id']}", "calendar.event", "event_id"),
    Rule("calendar_answer", "calendar.invitation_answered", lambda p: _ids(p.get("organizer_id")),
         lambda p: str(_("A participant answered your invitation")),
         lambda p: f"/calendar/{p['event_id']}", "calendar.event", "event_id"),
    Rule("calendar_rescheduled", "calendar.event_updated",
         lambda p: _ids(p.get("participant_ids")) - _ids(p.get("declined_ids")),
         lambda p: str(_("The time of an event has changed")),
         lambda p: f"/calendar/{p['event_id']}", "calendar.event", "event_id", applies=_rescheduled),
    Rule("calendar_removed", "calendar.participant_removed", lambda p: _ids(p.get("user_id")),
         lambda p: str(_("You have been removed from an event")),
         lambda p: f"/calendar/{p['event_id']}", "calendar.event", "event_id"),
    Rule("calendar_cancelled", "calendar.event_cancelled",
         lambda p: _ids(p.get("participant_ids"), p.get("organizer_id")),
         lambda p: str(_("An event has been cancelled")),
         lambda p: f"/calendar/{p['event_id']}", "calendar.event", "event_id"),
    # Module 31: HR computes recipients (managers, HR officers) and the text of N01–N13 itself.
    Rule("hr_alert", "hr.alert", lambda p: _ids(p.get("recipient_ids")),
         lambda p: str(p.get("title", "")),
         lambda p: str(p.get("link", "/hr")), "hr.employee", "employee_id"),
    # Module 33: Présences et congés computes recipients, title and link of N01–N12 itself.
    Rule("attendance_alert", "attendance.alert", lambda p: _ids(p.get("recipient_ids")),
         lambda p: str(p.get("title", "")),
         lambda p: str(p.get("link", "/attendance")), "hr.employee", "employee_id"),
    # Module 78: Planning d'équipes computes recipients, title and link of N01–N05 itself.
    Rule("shifts_alert", "shifts.alert", lambda p: _ids(p.get("recipient_ids")),
         lambda p: str(p.get("title", "")),
         lambda p: str(p.get("link", "/shifts")), "shifts.roster", "roster_id"),
    # Module 35: Maintenance computes recipients, title and link of N01–N03, N06 itself.
    *[Rule("maintenance_alert", ev, lambda p: _ids(p.get("recipient_ids")), lambda p: str(p.get("title", "")),
           lambda p: str(p.get("link", "/maintenance")), "maintenance.object", "id")
      for ev in ("maintenance.request_created", "maintenance.request_rejected", "maintenance.work_order_planned",
                 "maintenance.preventive_generated", "maintenance.work_order_overdue",
                 "maintenance.warranty_expiring")],
    # Module 134: Helpdesk computes recipients, title and link of N01–N05 itself.
    *[Rule("helpdesk_alert", ev, lambda p: _ids(p.get("recipient_ids")), lambda p: str(p.get("title", "")),
           lambda p: str(p.get("link", "/helpdesk")), "helpdesk.object", "id")
      for ev in ("helpdesk.ticket_created", "helpdesk.ticket_assigned", "helpdesk.ticket_resolved",
                 "helpdesk.comment_added", "helpdesk.license_expiring")],
    *[Rule("quality_alert", ev, lambda p: _ids(p.get("recipient_ids")), lambda p: str(p.get("title", "")),
           lambda p: str(p.get("link", "/quality")), "quality.object", "id")
      for ev in ("quality.nc_declared", "quality.nc_to_verify", "quality.nc_closed", "quality.action_assigned",
                 "quality.action_overdue")],
    *[Rule("field_service_alert", ev, lambda p: _ids(p.get("recipient_ids")), lambda p: str(p.get("title", "")),
           lambda p: str(p.get("link", "/field")), "field_service.intervention", "id")
      for ev in ("field_service.intervention_scheduled", "field_service.intervention_done",
                 "field_service.visit_failed", "field_service.intervention_late")],
    *[Rule("legal_alert", ev, lambda p: _ids(p.get("recipient_ids")), lambda p: str(p.get("title", "")),
           lambda p: str(p.get("link", "/legal")), "legal.matter", "id")
      for ev in ("legal.advice_requested", "legal.matter_assigned", "legal.matter_closed", "legal.hearing_reminder",
                 "legal.deadline_reminder", "legal.deadline_overdue", "legal.review_due")],
    *[Rule("internal_audit_alert", ev, lambda p: _ids(p.get("recipient_ids")), lambda p: str(p.get("title", "")),
           lambda p: str(p.get("link", "/internal-audit")), "internal_audit.audit", "id")
      for ev in ("internal_audit.audit_planned", "internal_audit.report_drafted", "internal_audit.report_issued",
                 "internal_audit.action_implemented", "internal_audit.action_reminder",
                 "internal_audit.action_overdue", "internal_audit.response_overdue")],
    *[Rule("fleet_alert", ev, lambda p: _ids(p.get("recipient_ids")), lambda p: str(p.get("title", "")),
           lambda p: str(p.get("link", "/fleet")), "fleet.object", "id")
      for ev in ("fleet.round_planned", "fleet.delivery_failed", "fleet.document_expiring", "fleet.document_expired",
                 "fleet.licence_expiring", "fleet.service_due", "fleet.fuel_anomaly", "fleet.incident_reported")],
    *[Rule("privacy_alert", ev, lambda p: _ids(p.get("recipient_ids")), lambda p: str(p.get("title", "")),
           lambda p: str(p.get("link", "/privacy")), "privacy.object", "id")
      for ev in ("privacy.request_assigned", "privacy.request_due_soon", "privacy.request_overdue",
                 "privacy.breach_declared", "privacy.breach_deadline", "privacy.dpia_submitted",
                 "privacy.review_due")],
    Rule("dashboards_alert", "dashboards.alert_triggered", lambda p: _ids(p.get("recipient_ids")),
         lambda p: str(p.get("title", "")), lambda p: str(p.get("link", "/dashboards")), "dashboards.object", "id"),
]

CODES = sorted({r.code for r in RULES})
