"""F04–F07 — incidents: report, victims and witnesses, investigation (cause tree), declaration, closing."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.hr.models import Employee
from omni.core import audit
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied

from .. import events
from .. import models as m
from .. import permissions as perms
from ..settings import as_bool, as_int
from .common import actor_or_none, can, managers, next_number, notify, require

S = m.Incident.Status


def _locked(i: m.Incident) -> m.Incident:
    return m.Incident.objects.select_for_update().get(pk=i.pk)


def can_see(actor, incident: m.Incident) -> bool:
    return can(actor, perms.VIEW, incident.entity_id) or (
        actor is not None and incident.reported_by_id == getattr(actor, "pk", None))


@transaction.atomic
def report_incident(*, actor, entity_id: int, kind: str, site: m.Site, occurred_at: dt.datetime, title: str,
                    description: str, zone: m.Zone | None = None, immediate_measures: str = "",
                    hazard: m.Hazard | None = None) -> m.Incident:
    """A04 — anyone with ohs.declare (P13) reports; RG05 not in the future; RG06 declaration deadline."""
    if as_bool("incident.self_report", entity_id):
        require(actor, perms.DECLARE, entity_id)
    else:
        require(actor, perms.MANAGE, entity_id)
    if kind not in m.Incident.Kind.values:
        raise ValidationError({"kind": _("Unknown value.")})
    if site.entity_id != entity_id or not site.is_active:
        raise ValidationError({"site_id": _("Unknown value.")})
    if zone is not None and zone.site_id != site.pk:
        raise ValidationError({"zone_id": _("The zone is not on this site.")})
    if occurred_at > timezone.now() + dt.timedelta(minutes=5):
        raise ValidationError({"occurred_at": _("The date is in the future.")})
    if not (title or "").strip() or not (description or "").strip():
        raise ValidationError({"description": _("Describe what happened.")})
    i = m.Incident(entity_id=entity_id, kind=kind, site=site, zone=zone, occurred_at=occurred_at,
                   title=title.strip(), description=description.strip(), immediate_measures=immediate_measures or "",
                   hazard=hazard if hazard is not None and hazard.entity_id == entity_id else None,
                   reported_by=actor_or_none(actor), created_by=actor_or_none(actor))
    i.number = next_number("incident", entity_id, timezone.localtime(occurred_at).date())
    if i.declarable:
        i.declaration_due = occurred_at + dt.timedelta(hours=as_int("declaration.delay_hours", entity_id))
    i.save()
    audit.log(actor=actor, action=events.INCIDENT_REPORTED, obj=i, data={"kind": kind})
    events.emit(events.INCIDENT_REPORTED, entity_id=entity_id, incident_id=str(i.pk), number=i.number, kind=kind,
                declarable=i.declarable)
    recipients = managers(entity_id) | ({site.manager_id} if site.manager_id else set())
    notify("N01", entity_id=entity_id, title=_("Incident %(n)s reported: %(t)s") % {"n": i.number, "t": i.title},
           recipients=recipients, link=f"/ohs/incidents/{i.pk}", actor=actor, incident_id=str(i.pk))
    return i


def _editable(actor, i: m.Incident) -> None:
    """Managers edit an open incident; the reporter may complete it while it is only reported."""
    if not i.is_open:
        raise InvalidTransition(i.status, "edit")
    if can(actor, perms.MANAGE, i.entity_id):
        return
    if i.status == S.REPORTED and actor is not None and i.reported_by_id == getattr(actor, "pk", None):
        return
    raise PermissionDenied(perms.MANAGE)


@transaction.atomic
def add_victim(*, actor, incident: m.Incident, employee: Employee | None = None, external_name: str = "",
               injury: str = "", body_part: str = "", lost_days: int = 0, sick_leave_from: dt.date | None = None,
               sick_leave_to: dt.date | None = None, medical_note: str = "") -> m.Victim:
    """A05 — RG07 the victim is an employee of the entity or a named outsider."""
    i = _locked(incident)
    _editable(actor, i)
    if employee is not None and employee.entity_id != i.entity_id:
        raise ValidationError({"employee_id": _("Unknown value.")})
    if employee is None and not external_name.strip():
        raise ValidationError({"employee_id": _("Choose an employee or give a name.")})
    if sick_leave_to and (not sick_leave_from or sick_leave_to < sick_leave_from):
        raise ValidationError({"sick_leave_to": _("The end is before the start.")})
    if lost_days < 0:
        raise ValidationError({"lost_days": _("Out of range.")})
    if sick_leave_from and not lost_days:
        end = sick_leave_to or sick_leave_from
        lost_days = (end - sick_leave_from).days + 1
    v = m.Victim.objects.create(entity_id=i.entity_id, incident=i, employee=employee,
                                external_name=external_name.strip(), injury=injury, body_part=body_part,
                                lost_days=lost_days, sick_leave_from=sick_leave_from, sick_leave_to=sick_leave_to,
                                medical_note=medical_note, created_by=actor_or_none(actor))
    audit.log(actor=actor, action="ohs.victim_added", obj=i, data={"victim": str(v.pk)})
    return v


@transaction.atomic
def update_victim(*, actor, victim: m.Victim, lost_days: int | None = None, sick_leave_to: dt.date | None = None,
                  injury: str | None = None) -> m.Victim:
    """A05b — extend a sick leave or correct the lost days (managers only, sensitive data)."""
    i = _locked(victim.incident)
    if i.status in (S.DISMISSED,):
        raise InvalidTransition(i.status, "edit")
    require(actor, perms.VIEW_MEDICAL, i.entity_id)
    if sick_leave_to is not None:
        if not victim.sick_leave_from or sick_leave_to < victim.sick_leave_from:
            raise ValidationError({"sick_leave_to": _("The end is before the start.")})
        victim.sick_leave_to = sick_leave_to
        if lost_days is None:
            lost_days = (sick_leave_to - victim.sick_leave_from).days + 1
    if lost_days is not None:
        if lost_days < 0:
            raise ValidationError({"lost_days": _("Out of range.")})
        victim.lost_days = lost_days
    if injury is not None:
        victim.injury = injury
    victim.save()
    audit.log(actor=actor, action="ohs.victim_updated", obj=i, data={"victim": str(victim.pk)})
    return victim


@transaction.atomic
def add_witness(*, actor, incident: m.Incident, name: str, contact: str = "", statement: str = "") -> m.Witness:
    i = _locked(incident)
    _editable(actor, i)
    if not name.strip():
        raise ValidationError({"name": _("This field is required.")})
    return m.Witness.objects.create(entity_id=i.entity_id, incident=i, name=name.strip(), contact=contact,
                                    statement=statement, created_by=actor_or_none(actor))


@transaction.atomic
def start_investigation(*, actor, incident: m.Incident, investigator_id: int | None = None) -> m.Incident:
    """A06 — reported → under investigation."""
    i = _locked(incident)
    require(actor, perms.MANAGE, i.entity_id)
    if i.status != S.REPORTED:
        raise InvalidTransition(i.status, S.INVESTIGATING)
    i.status = S.INVESTIGATING
    i.investigator_id = investigator_id or getattr(actor, "pk", None)
    i.save(update_fields=["status", "investigator", "updated_at"])
    audit.log(actor=actor, action="ohs.investigation_started", obj=i)
    if i.investigator_id:
        notify("N02", entity_id=i.entity_id, title=_("Investigate incident %(n)s") % {"n": i.number},
               recipients={i.investigator_id}, link=f"/ohs/incidents/{i.pk}", actor=actor)
    return i


def _cause_tree(raw) -> list[dict]:
    """RG08 — each cause has an id and a label; its parent is another cause (or none); no cycle."""
    if not isinstance(raw, list):
        raise ValidationError({"causes": _("Invalid cause tree.")})
    nodes, ids = [], set()
    for c in raw:
        if not isinstance(c, dict) or not str(c.get("id", "")).strip() or not str(c.get("label", "")).strip():
            raise ValidationError({"causes": _("Each cause needs an identifier and a label.")})
        cid = str(c["id"]).strip()
        if cid in ids:
            raise ValidationError({"causes": _("Duplicate cause identifier.")})
        ids.add(cid)
        nodes.append({"id": cid, "label": str(c["label"]).strip()[:300],
                      "parent": str(c["parent"]).strip() if c.get("parent") not in (None, "") else None})
    parents = {n["id"]: n["parent"] for n in nodes}
    for n in nodes:
        if n["parent"] is not None and n["parent"] not in ids:
            raise ValidationError({"causes": _("Unknown parent cause.")})
        seen, cur = set(), n["id"]
        while cur is not None:
            if cur in seen:
                raise ValidationError({"causes": _("The cause tree has a loop.")})
            seen.add(cur)
            cur = parents[cur]
    return nodes


@transaction.atomic
def save_investigation(*, actor, incident: m.Incident, causes=None, findings: str | None = None) -> m.Incident:
    """A07 — cause tree and findings of the investigation."""
    i = _locked(incident)
    require(actor, perms.MANAGE, i.entity_id)
    if i.status not in (S.INVESTIGATING, S.ACTIONS):
        raise InvalidTransition(i.status, "investigate")
    if causes is not None:
        i.causes = _cause_tree(causes)
    if findings is not None:
        i.findings = findings.strip()
    i.save(update_fields=["causes", "findings", "updated_at"])
    audit.log(actor=actor, action="ohs.investigation_saved", obj=i, data={"causes": len(i.causes)})
    return i


@transaction.atomic
def declare(*, actor, incident: m.Incident, declared_on: dt.date, reference: str) -> m.Incident:
    """A08 — record the declaration to the social security body (pack pays). RG09."""
    i = _locked(incident)
    require(actor, perms.MANAGE, i.entity_id)
    if not i.declarable:
        raise ValidationError({"kind": _("This kind of incident is not declared.")})
    if not i.is_open or i.declared_on:
        raise InvalidTransition(i.status, "declare")
    if not i.victims.filter(employee__isnull=False).exists():
        raise ValidationError({"victims": _("Add the injured employee before declaring.")})
    if not (reference or "").strip():
        raise ValidationError({"reference": _("This field is required.")})
    if declared_on > timezone.localdate() or declared_on < timezone.localtime(i.occurred_at).date():
        raise ValidationError({"declared_on": _("Invalid date.")})
    i.declared_on, i.declaration_ref, i.declared_by = declared_on, reference.strip(), actor_or_none(actor)
    i.save(update_fields=["declared_on", "declaration_ref", "declared_by", "updated_at"])
    late = bool(i.declaration_due and declared_on > timezone.localtime(i.declaration_due).date())
    audit.log(actor=actor, action=events.ACCIDENT_DECLARED, obj=i, data={"late": late})
    events.emit(events.ACCIDENT_DECLARED, entity_id=i.entity_id, incident_id=str(i.pk), number=i.number, late=late)
    return i


@transaction.atomic
def close_incident(*, actor, incident: m.Incident) -> m.Incident:
    """A10 — RG10: declared if declarable, findings recorded (except near miss / dangerous), no open action."""
    i = _locked(incident)
    require(actor, perms.MANAGE, i.entity_id)
    if i.status not in (S.INVESTIGATING, S.ACTIONS):
        raise InvalidTransition(i.status, S.CLOSED)
    if i.declarable and not i.declared_on:
        raise ValidationError({"declared_on": _("Declare the accident before closing.")})
    if i.kind not in (m.Incident.Kind.NEAR_MISS, m.Incident.Kind.DANGEROUS) and not i.findings:
        raise ValidationError({"findings": _("Record the investigation findings before closing.")})
    if i.actions.filter(status="open").exists():
        raise ValidationError({"actions": _("Some actions are still open.")})
    i.status, i.closed_at = S.CLOSED, timezone.now()
    i.save(update_fields=["status", "closed_at", "updated_at"])
    audit.log(actor=actor, action=events.INCIDENT_CLOSED, obj=i)
    events.emit(events.INCIDENT_CLOSED, entity_id=i.entity_id, incident_id=str(i.pk), number=i.number)
    return i


@transaction.atomic
def dismiss_incident(*, actor, incident: m.Incident, reason: str) -> m.Incident:
    """A11 — never deleted: dismissed with a reason, and never once declared (RG11)."""
    i = _locked(incident)
    require(actor, perms.MANAGE, i.entity_id)
    if i.status not in (S.REPORTED, S.INVESTIGATING):
        raise InvalidTransition(i.status, S.DISMISSED)
    if i.declared_on:
        raise ValidationError({"declared_on": _("A declared accident cannot be dismissed.")})
    if not (reason or "").strip():
        raise ValidationError({"reason": _("This field is required.")})
    i.status, i.dismiss_reason, i.closed_at = S.DISMISSED, reason.strip(), timezone.now()
    i.save(update_fields=["status", "dismiss_reason", "closed_at", "updated_at"])
    audit.log(actor=actor, action="ohs.incident_dismissed", obj=i, data={"reason": i.dismiss_reason})
    return i
