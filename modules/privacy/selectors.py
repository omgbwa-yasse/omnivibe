"""Reads of module 125: visibility (RG14), allowed actions, reports R01–R03."""
from __future__ import annotations

import datetime as dt

from django.db.models import Count, F, Q, QuerySet
from django.utils import timezone

from omni.core.permissions import filter_queryset, has_perm

from . import permissions as perms
from .models import Breach, ImpactAssessment, LegalBasis, Processing, SubjectRequest

R = SubjectRequest.Status


def is_dpo(user, entity_id: int, unit_id=None) -> bool:
    return has_perm(user, perms.MANAGE, entity_id=entity_id, unit_id=unit_id) or \
        has_perm(user, perms.ADMIN, entity_id=entity_id, unit_id=unit_id)


def visible_processings(user) -> QuerySet[Processing]:
    qs = Processing.objects.select_related("unit", "owner")
    if not user.is_authenticated:
        return qs.none()
    scoped = filter_queryset(qs, user, perms.VIEW, unit_field="unit_id") | \
        filter_queryset(qs, user, perms.MANAGE, unit_field="unit_id") | \
        filter_queryset(qs, user, perms.ADMIN, unit_field="unit_id")
    return qs.filter(Q(pk__in=scoped.values("pk")) | Q(owner_id=user.pk))


def visible_requests(user) -> QuerySet[SubjectRequest]:
    """RG14 — requests (and the requester's identity): DPO and the person in charge only."""
    qs = SubjectRequest.objects.select_related("handler", "identity_verified_by")
    if not user.is_authenticated:
        return qs.none()
    dpo = filter_queryset(qs, user, perms.MANAGE) | filter_queryset(qs, user, perms.ADMIN)
    return qs.filter(Q(pk__in=dpo.values("pk")) | Q(handler_id=user.pk))


def visible_breaches(user) -> QuerySet[Breach]:
    qs = Breach.objects.select_related("declared_by")
    if not user.is_authenticated:
        return qs.none()
    dpo = filter_queryset(qs, user, perms.MANAGE) | filter_queryset(qs, user, perms.ADMIN)
    return qs.filter(Q(pk__in=dpo.values("pk")) | Q(declared_by_id=user.pk))


def can_edit_dpia(user, p: Processing) -> bool:
    return p.owner_id == user.pk or is_dpo(user, p.entity_id, p.unit_id)


def processing_actions(user, p: Processing) -> list[str]:
    out = []
    dpo = is_dpo(user, p.entity_id, p.unit_id)
    if dpo and p.status != Processing.Status.RETIRED:
        out += ["update", "retire"]
    if dpo and p.status != Processing.Status.ACTIVE:
        out.append("activate")
    if dpo and p.status == Processing.Status.ACTIVE:
        out.append("review")
    if can_edit_dpia(user, p):
        out.append("dpia")
    if dpo:
        out.append("dpia_review")
    return out


def request_actions(user, r: SubjectRequest) -> list[str]:
    dpo, handler = is_dpo(user, r.entity_id), r.handler_id == user.pk
    out = []
    if r.status in SubjectRequest.OPEN:
        if dpo:
            out.append("assign")
        if dpo or handler:
            out += ["verify", "extend", "answer", "reject", "note", "find", "update"]
    if r.status in (R.ANSWERED, R.REJECTED) and (dpo or handler):
        out.append("close")
    return out


def breach_actions(user, b: Breach) -> list[str]:
    if not is_dpo(user, b.entity_id) or b.status == Breach.Status.CLOSED:
        return ["note"] if b.status != Breach.Status.CLOSED and b.declared_by_id == user.pk else []
    return ["assess", "authority", "subjects", "close", "note"]


def latest_dpia(p: Processing) -> ImpactAssessment | None:
    return p.assessments.order_by("-version").first()


# ---------------------------------------------------------------- reports


def report_registry(entity_id: int, today: dt.date | None = None) -> dict:
    """R01."""
    today = today or timezone.localdate()
    active = Processing.objects.filter(entity_id=entity_id, status=Processing.Status.ACTIVE)
    sensitive = active.filter(data_categories__sensitive=True).distinct()
    need_dpia = active.filter(Q(dpia_required=True) | Q(pk__in=sensitive.values("pk"))).distinct()
    validated = ImpactAssessment.objects.filter(status=ImpactAssessment.Status.VALIDATED).values("processing_id")
    return {"active": active.count(),
            "draft": Processing.objects.filter(entity_id=entity_id, status=Processing.Status.DRAFT).count(),
            "by_basis": {k: v for k, v in active.values_list("legal_basis").annotate(n=Count("id"))},
            "bases": list(LegalBasis.values),
            "sensitive": sensitive.count(), "transfers": active.exclude(transfer_countries="").count(),
            "review_overdue": active.filter(next_review_on__lt=today).count(),
            "dpia_missing": need_dpia.exclude(pk__in=validated).count()}


def report_requests(entity_id: int, start: dt.date, end: dt.date, today: dt.date | None = None) -> dict:
    """R02 — requests received in the period; on time = answered (or rejected) by the due date."""
    today = today or timezone.localdate()
    qs = SubjectRequest.objects.filter(entity_id=entity_id, received_on__gte=start, received_on__lte=end)
    done = qs.filter(answered_on__isnull=False)
    on_time = done.filter(answered_on__lte=F("due_on")).count()
    days = [(a - r).days for a, r in done.values_list("answered_on", "received_on")]
    open_qs = SubjectRequest.objects.filter(entity_id=entity_id, status__in=SubjectRequest.OPEN)
    return {"received": qs.count(), "by_kind": dict(qs.values_list("kind").annotate(n=Count("id"))),
            "by_status": dict(qs.values_list("status").annotate(n=Count("id"))),
            "open": open_qs.count(), "overdue": open_qs.filter(due_on__lt=today).count(),
            "answered": done.count(), "on_time": on_time,
            "on_time_rate": round(100 * on_time / done.count(), 1) if done.count() else 0,
            "average_days": round(sum(days) / len(days), 1) if days else 0}


def report_breaches(entity_id: int, start: dt.date, end: dt.date) -> dict:
    """R03 — breaches discovered in the period."""
    qs = Breach.objects.filter(entity_id=entity_id, discovered_at__date__gte=start, discovered_at__date__lte=end)
    notifiable = qs.filter(risk__in=(Breach.Risk.RISK, Breach.Risk.HIGH))
    notified = notifiable.filter(authority_notified_at__isnull=False)
    on_time = notified.filter(authority_notified_at__lte=F("notify_deadline")).count()
    return {"total": qs.count(), "by_risk": dict(qs.values_list("risk").annotate(n=Count("id"))),
            "open": qs.exclude(status=Breach.Status.CLOSED).count(), "notifiable": notifiable.count(),
            "notified": notified.count(), "on_time": on_time,
            "on_time_rate": round(100 * on_time / notified.count(), 1) if notified.count() else 0}


def registry_pdf(entity_id: int) -> bytes:
    """Register of processing activities (RGPD art. 30 / loi camerounaise 2024-017) as a printable PDF."""
    from django.utils.translation import gettext as _

    from modules.documents.services import render_pdf
    rows = (Processing.objects.filter(entity_id=entity_id, status=Processing.Status.ACTIVE)
            .select_related("unit", "owner").prefetch_related("data_categories").order_by("number"))
    today = timezone.localdate().strftime("%d/%m/%Y")
    lines: list[str] = [_("Register of processing activities — %(d)s") % {"d": today},
                        _("%(n)s active processing activities") % {"n": len(rows)}, ""]
    for p in rows:
        cats = ", ".join(f"{c.label()}{' *' if c.sensitive else ''}" for c in p.data_categories.all())
        lines += [f"{p.number} — {p.name}",
                  _("Purpose: %(v)s") % {"v": p.purpose or "—"},
                  _("Legal basis: %(v)s") % {"v": p.get_legal_basis_display()},
                  _("Data subjects: %(v)s") % {"v": p.subjects or "—"},
                  _("Data categories: %(v)s") % {"v": cats or "—"},
                  _("Recipients: %(v)s") % {"v": p.recipients or "—"},
                  _("Processors: %(v)s") % {"v": p.processors or "—"},
                  _("Transfers outside the country: %(v)s") % {
                      "v": f"{p.transfer_countries} ({p.transfer_safeguard or '—'})" if p.transfer_countries else "—"},
                  _("Retention: %(v)s") % {"v": p.retention or "—"},
                  _("Security measures: %(v)s") % {"v": p.security_measures or "—"},
                  _("Responsible unit: %(v)s") % {"v": p.unit.name if p.unit_id else "—"},
                  _("Next review: %(v)s") % {"v": p.next_review_on.strftime("%d/%m/%Y") if p.next_review_on else "—"},
                  ""]
    lines.append(_("* sensitive data"))
    return render_pdf(entity_id=entity_id, body="\n".join(lines), title=_("Register of processing activities"))
