"""RG01 only a member (or a holder of projects.change_project) records time, for himself, on an active project; a
manager may record for a member; RG02 hours > 0 and at most P02 per person and day; RG03 the rate is frozen at
entry: member rate, else project rate, else P01; RG04 invoicing takes the billable, not yet invoiced entries up to a
date, one line per person, needs a customer; RG05 an invoiced entry cannot be deleted."""

from __future__ import annotations

import datetime as dt
from collections import defaultdict
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from modules.projects import permissions as P
from modules.projects.models import Project, ProjectMember, ProjectTask
from omni.core import audit
from omni.core.permissions import PermissionDenied, has_perm
from omni.core.settings import get_setting
from omni.vertical import bill

from .models import Billing, Rate, TimeEntry

NAME = "projects_timesheet_billing"
ACTIVE = ("active", "in_progress", "draft", "on_hold")


def billing(p: Project) -> Billing:
    return Billing.objects.get_or_create(project=p, defaults={"entity_id": p.entity_id})[0]


def is_member(user, p: Project) -> bool:
    return ProjectMember.objects.filter(project=p, user=user).exclude(role="observer").exists()


def can_manage(user, p: Project) -> bool:
    return p.manager_id == user.pk or has_perm(user, P.CHANGE, entity_id=p.entity_id)


def rate_for(p: Project, user) -> Decimal:
    b = billing(p)
    r = Rate.objects.filter(billing=b, user=user).first()
    if r:
        return r.hourly_rate
    return b.hourly_rate or Decimal(str(get_setting(NAME, "default_rate", entity=p.entity_id) or 0))


def _dec(v, field: str) -> Decimal:
    try:
        return Decimal(str(v).replace(",", "."))
    except (InvalidOperation, TypeError):
        raise ValidationError({field: ["Nombre invalide."]}) from None


@transaction.atomic
def record(
    *,
    actor,
    project: Project,
    hours,
    date: dt.date | None = None,
    note: str = "",
    billable: bool = True,
    link: ProjectTask | None = None,
    user=None,
) -> TimeEntry:
    user = user or actor
    if not (is_member(actor, project) or can_manage(actor, project)):
        raise PermissionDenied("projects_timesheet_billing.record")
    if user != actor and not can_manage(actor, project):
        raise PermissionDenied("projects_timesheet_billing.record_for_other")
    if project.status in ("closed", "cancelled"):
        raise ValidationError({"project": ["Le projet est clos."]})
    h = _dec(hours, "hours")
    date = date or timezone.localdate()
    if h <= 0:
        raise ValidationError({"hours": ["Les heures doivent être positives."]})
    if date > timezone.localdate():
        raise ValidationError({"date": ["Pas de temps dans le futur."]})
    limit = Decimal(int(get_setting(NAME, "max_hours", entity=project.entity_id) or 24))
    day = TimeEntry.objects.filter(user=user, date=date).aggregate(h=Sum("hours"))["h"] or Decimal(0)
    if day + h > limit:
        raise ValidationError({"hours": [f"Au plus {limit} h par jour ({day} h déjà saisies le {date:%d/%m})."]})
    if link is not None and link.project_id != project.pk:
        raise ValidationError({"link": ["Cette tâche n'appartient pas au projet."]})
    return TimeEntry.objects.create(
        entity_id=project.entity_id,
        project=project,
        link=link,
        user=user,
        date=date,
        hours=h,
        note=note.strip()[:255],
        billable=billable,
        rate=rate_for(project, user),
    )


def delete(*, actor, entry: TimeEntry) -> None:
    if entry.invoice_id:
        raise ValidationError({"entry": ["Ce temps est déjà facturé."]})
    if entry.user != actor and not can_manage(actor, entry.project):
        raise PermissionDenied("projects_timesheet_billing.delete")
    entry.delete()


def configure(*, actor, project: Project, customer=None, hourly_rate=None, member_rates: dict | None = None) -> Billing:
    if not can_manage(actor, project):
        raise PermissionDenied("projects_timesheet_billing.configure")
    b = billing(project)
    if customer is not None:
        b.customer = customer
    if hourly_rate not in (None, ""):
        b.hourly_rate = _dec(hourly_rate, "hourly_rate")
    b.save()
    for uid, r in (member_rates or {}).items():
        if r in (None, ""):
            Rate.objects.filter(billing=b, user_id=uid).delete()
        else:
            Rate.objects.update_or_create(billing=b, user_id=uid, defaults={"hourly_rate": _dec(r, "rate")})
    return b


@transaction.atomic
def invoice(*, actor, project: Project, until: dt.date | None = None):
    if not can_manage(actor, project):
        raise PermissionDenied("projects_timesheet_billing.invoice")
    b = billing(project)
    if b.customer_id is None:
        raise ValidationError({"customer": ["Choisissez le client du projet."]})
    until = until or timezone.localdate()
    entries = list(
        TimeEntry.objects.select_for_update()
        .filter(project=project, billable=True, invoice__isnull=True, date__lte=until)
        .select_related("user")
    )
    if not entries:
        raise ValidationError({"entries": ["Aucun temps facturable à facturer."]})
    groups: dict[tuple, Decimal] = defaultdict(Decimal)
    for e in entries:
        groups[(e.user.get_full_name() or e.user.get_username(), e.rate)] += e.hours
    first, last = min(e.date for e in entries), max(e.date for e in entries)
    rate = Decimal(str(get_setting(NAME, "tax_rate", entity=project.entity_id) or 0))
    lines = [
        {
            "label": f"{project.name} — {who}, {first:%d/%m} au {last:%d/%m/%Y}",
            "quantity": h,
            "unit_price": r,
            "tax_rate": rate,
        }
        for (who, r), h in sorted(groups.items())
    ]
    doc = bill(
        entity_id=project.entity_id, customer=b.customer, actor=actor, origin=f"projects:{project.pk}:time", lines=lines
    )
    TimeEntry.objects.filter(pk__in=[e.pk for e in entries]).update(invoice=doc)
    audit.log(
        actor=actor,
        action="projects_timesheet_billing.invoiced",
        obj=project,
        entity_id=project.entity_id,
        data={"invoice": doc.number, "hours": str(sum(e.hours for e in entries))},
    )
    return doc


def summary(project: Project, user) -> dict:
    b = billing(project)
    qs = TimeEntry.objects.filter(project=project).select_related("user", "link__task", "invoice")
    manage = can_manage(user, project)
    if not manage:
        qs = qs.filter(user=user)
    rows = [
        {
            "id": e.pk,
            "date": e.date.isoformat(),
            "user": e.user.get_full_name() or e.user.get_username(),
            "user_id": e.user_id,
            "task": e.link.task.title if e.link_id else "",
            "hours": str(e.hours),
            "note": e.note,
            "billable": e.billable,
            "rate": str(e.rate) if manage else None,
            "invoice": e.invoice.number if e.invoice_id else "",
        }
        for e in qs[:300]
    ]
    todo = TimeEntry.objects.filter(project=project, billable=True, invoice__isnull=True)
    members = [
        {
            "id": m.user_id,
            "name": m.user.get_full_name() or m.user.get_username(),
            "rate": str(rate_for(project, m.user)),
        }
        for m in project.members.select_related("user")
    ]
    return {
        "project": {"id": str(project.pk), "code": project.code, "name": project.name},
        "customer": {"id": str(b.customer_id), "name": str(b.customer)} if b.customer_id else None,
        "hourly_rate": str(b.hourly_rate) if b.hourly_rate is not None else "",
        "default_rate": str(get_setting(NAME, "default_rate", entity=project.entity_id)),
        "entries": rows,
        "members": members if manage else [],
        "tasks": [
            {"id": t.pk, "title": t.task.title}
            for t in ProjectTask.objects.filter(project=project).select_related("task")
        ],
        "to_invoice": {
            "hours": str(todo.aggregate(h=Sum("hours"))["h"] or 0),
            "amount": str(sum((e.hours * e.rate for e in todo), Decimal(0))),
        }
        if manage
        else None,
        "customers": _customers(project) if manage else [],
        "can_manage": manage,
        "can_record": manage or is_member(user, project),
    }


def _customers(project: Project) -> list[dict]:
    from modules.contacts.models import Contact

    qs = Contact.objects.filter(entity_id=project.entity_id).order_by("-kind", "name")[:300]
    return [{"id": str(c.pk), "name": c.name} for c in qs]
