"""Rules of the care sub-domains of module 39 (RG20–RG34): maternity, vaccination, imaging, theatre."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.settings import get_setting
from omni.vertical import require

from .models import (
    AntenatalVisit,
    Delivery,
    ImagingRequest,
    MedicalAct,
    Newborn,
    Patient,
    Pregnancy,
    ScheduleDose,
    Surgery,
    Vaccination,
)

M = "hospital"


def _p(key, entity_id):
    return get_setting(M, key, entity=entity_id)


def weeks_between(start: dt.date, day: dt.date) -> Decimal:
    return (Decimal((day - start).days) / 7).quantize(Decimal("0.1"))


# ── Maternity ────────────────────────────────────────────────────────────────────────────────


def validate_pregnancy(p: Pregnancy) -> None:
    """RG20 a pregnancy concerns a woman; LMP not in the future; one ongoing pregnancy per patient;
    expected delivery date = LMP + 280 days (Naegele)."""
    require(p.patient.sex == "f", "RG20", _("The patient is not a woman."), "patient")
    require(p.last_period <= timezone.localdate(), "RG20", _("The last period date is in the future."), "last_period")
    others = Pregnancy.objects.filter(patient=p.patient, status="ongoing").exclude(pk=p.pk)
    require(not others.exists(), "RG20", _("This patient already has an ongoing pregnancy."), "patient")
    p.due_date = p.last_period + dt.timedelta(days=280)


def validate_visit(v: AntenatalVisit) -> None:
    """RG21 ANC visit on an ongoing pregnancy: rank and gestational age computed, next visit proposed
    after P10 days."""
    preg = v.pregnancy
    require(preg.status == "ongoing", "RG21", _("The pregnancy is closed."))
    require(v.date >= preg.last_period, "RG21", _("The visit is before the pregnancy."), "date")
    v.weeks = weeks_between(preg.last_period, v.date)
    if not v.pk:
        v.rank = preg.visits.count() + 1
    if not v.next_visit:
        v.next_visit = v.date + dt.timedelta(days=int(_p("maternity.visit_interval_days", v.entity_id) or 28))


def validate_delivery(d: Delivery) -> None:
    """RG22 a delivery closes the pregnancy (status « delivered ») and records the term."""
    preg = d.pregnancy
    require(preg.status in ("ongoing", "delivered"), "RG22", _("The pregnancy has ended."))
    d.weeks = weeks_between(preg.last_period, timezone.localtime(d.date).date())
    if preg.status == "ongoing":
        Pregnancy.objects.filter(pk=preg.pk).update(status="delivered")


@transaction.atomic
def validate_newborn(n: Newborn) -> None:
    """RG23 Apgar 0–10; a live newborn gets its own patient record (P11), linked to the mother's contact."""
    for score in (n.apgar_1, n.apgar_5):
        require(score is None or 0 <= score <= 10, "RG23", _("The Apgar score is between 0 and 10."))
    if n.alive and not n.patient_id and _p("maternity.newborn_record", n.entity_id):
        mother = n.delivery.pregnancy.patient
        from omni.vertical import assign_number

        child = Patient(
            entity_id=n.entity_id,
            contact=mother.contact,
            sex=n.sex,
            birth_date=timezone.localtime(n.delivery.date).date(),
            insurer=mother.insurer,
            policy_number=mother.policy_number,
            coverage_percent=mother.coverage_percent,
        )
        assign_number(child, module=M, setting="numbering.patient_pattern", name="patient")
        child.save()
        n.patient = child


def end_pregnancy(p: Pregnancy, actor, data) -> dict:
    """A22 end of a pregnancy without delivery (reason required)."""
    from omni.core.permissions import ensure_perm

    ensure_perm(actor, f"{M}.change_pregnancy", entity_id=p.entity_id)
    reason = (data or {}).get("reason", "").strip()
    require(p.status == "ongoing" and bool(reason), "RG22", _("Give the reason."))
    Pregnancy.objects.filter(pk=p.pk).update(status="ended", status_reason=reason)
    return {"status": "ended"}


# ── Vaccination ──────────────────────────────────────────────────────────────────────────────


def validate_vaccination(v: Vaccination) -> None:
    """RG24 dose given in order (previous dose recorded unless P12) and not in the future; next dose due
    computed from the calendar (age of the next dose, at least the interval since this dose)."""
    require(v.date <= timezone.localdate(), "RG24", _("The date is in the future."), "date")
    require(v.date >= v.patient.birth_date, "RG24", _("The date is before birth."), "date")
    if v.dose_number > 1 and not _p("vaccination.allow_out_of_order", v.entity_id):
        require(
            Vaccination.objects.filter(patient=v.patient, vaccine=v.vaccine, dose_number=v.dose_number - 1).exists(),
            "RG24",
            _("The previous dose is not recorded."),
            "dose_number",
        )
    current = ScheduleDose.objects.filter(vaccine=v.vaccine, dose_number=v.dose_number).first()
    nxt = ScheduleDose.objects.filter(vaccine=v.vaccine, dose_number=v.dose_number + 1).first()
    if nxt:
        by_age = v.patient.birth_date + dt.timedelta(days=nxt.age_days)
        gap = nxt.age_days - (current.age_days if current else 0)
        v.next_due = max(by_age, v.date + dt.timedelta(days=max(gap, 28)))
    else:
        v.next_due = None


def vaccination_card(p: Patient, actor=None, data=None) -> dict:
    """R10 vaccination card: every dose of the calendar with its status (given, due, overdue, upcoming)."""
    today = timezone.localdate()
    given = {(v.vaccine_id, v.dose_number): v for v in p.vaccinations.all()}
    grace = int(_p("vaccination.grace_days", p.entity_id) or 0)
    rows = []
    for d in ScheduleDose.objects.filter(entity_id=p.entity_id).select_related("vaccine"):
        due = p.birth_date + dt.timedelta(days=d.age_days)
        v = given.get((d.vaccine_id, d.dose_number))
        state = (
            "given"
            if v
            else "overdue"
            if due + dt.timedelta(days=grace) < today
            else ("due" if due <= today else "upcoming")
        )
        rows.append(
            {
                "vaccine": d.vaccine.name,
                "dose": d.dose_number,
                "label": d.label,
                "due": due.isoformat(),
                "given": v.date.isoformat() if v else None,
                "state": state,
            }
        )
    return {"patient": str(p), "doses": rows, "overdue": sum(r["state"] == "overdue" for r in rows)}


def overdue_vaccinations(*, entity_id: int) -> list[dict]:
    """N10 children with an overdue dose (daily reminder task, SMS through the notifications add-on)."""
    limit = timezone.localdate() - dt.timedelta(days=int(_p("vaccination.max_age_days", entity_id) or 2190))
    out = []
    for p in Patient.objects.filter(entity_id=entity_id, birth_date__gte=limit, archived_at__isnull=True):
        card = vaccination_card(p)
        if card["overdue"]:
            out.append({"patient_id": p.pk, "patient": card["patient"], "overdue": card["overdue"]})
    return out


# ── Imaging ──────────────────────────────────────────────────────────────────────────────────


def validate_imaging(r: ImagingRequest) -> None:
    """RG26 the consultation belongs to the patient; the report is frozen once signed."""
    if r.encounter_id:
        require(
            r.encounter.patient_id == r.patient_id, "RG26", _("The consultation is not this patient's."), "encounter"
        )
    if r.pk:
        old = ImagingRequest.objects.get(pk=r.pk)
        require(
            old.status != "reported" or (old.report == r.report and old.conclusion == r.conclusion),
            "RG26",
            _("A signed report cannot be changed."),
        )


def effect_perform(r: ImagingRequest, actor, data) -> None:
    r.performed_at = timezone.now()


def guard_report(r: ImagingRequest, actor, data) -> None:
    """RG27 a report needs a text and a conclusion; the examination is billed on the consultation."""
    require(bool(r.report.strip()) and bool(r.conclusion.strip()), "RG27", _("Write the report and the conclusion."))
    r.radiologist = r.radiologist or actor
    r.reported_at = timezone.now()
    if r.encounter_id and r.modality.price and r.encounter.status in ("open", "closed"):
        MedicalAct.objects.create(
            entity_id=r.entity_id,
            encounter=r.encounter,
            kind="exam",
            description=f"{r.modality.name} : {r.exam}",
            date=timezone.localdate(),
            unit_price=r.modality.price,
            performed_by=r.radiologist,
        )
        from .services import recompute

        recompute(r.encounter)


# ── Operating theatre ────────────────────────────────────────────────────────────────────────


def validate_surgery(s: Surgery) -> None:
    """RG30 no overlapping booking of a room (with P13 minutes of cleaning between two surgeries)."""
    gap = dt.timedelta(minutes=int(_p("theatre.turnover_minutes", s.entity_id) or 0))
    start, end = s.planned_at, s.planned_at + dt.timedelta(minutes=s.planned_minutes)
    for other in Surgery.objects.filter(room=s.room, status__in=["planned", "in_progress"]).exclude(pk=s.pk):
        o_end = other.planned_at + dt.timedelta(minutes=other.planned_minutes)
        require(
            not (other.planned_at < end + gap and start < o_end + gap),
            "RG30",
            _("The room is already booked: ") + f"{other.procedure} ({timezone.localtime(other.planned_at):%H:%M})",
            "planned_at",
        )


def guard_start(s: Surgery, actor, data) -> None:
    """RG31 the WHO « sign in » is checked before induction."""
    require(s.sign_in, "RG31", _("Complete the WHO checklist « sign in » first."))
    s.started_at = timezone.now()


def guard_finish(s: Surgery, actor, data) -> None:
    """RG32 « time out » and « sign out » checked and operative report written before closing."""
    require(s.time_out and s.sign_out, "RG32", _("Complete the WHO checklist (time out, sign out)."))
    require(bool(s.operative_report.strip()), "RG32", _("Write the operative report."))
    s.ended_at = timezone.now()
    if s.admission_id and s.admission.status == "admitted":
        price = Decimal(str(_p("theatre.default_fee", s.entity_id) or 0))
        if price:
            MedicalAct.objects.create(
                entity_id=s.entity_id,
                admission=s.admission,
                kind="procedure",
                description=s.procedure,
                date=timezone.localdate(),
                unit_price=price,
                performed_by=s.surgeon,
            )
            from .services import recompute

            recompute(s.admission)


def theatre_schedule(*, entity_id: int, day: dt.date) -> list[dict]:
    """R12 operating programme of a day, by room."""
    qs = Surgery.objects.filter(entity_id=entity_id, planned_at__date=day).exclude(status="cancelled")
    return [
        {
            "room": str(s.room),
            "time": f"{timezone.localtime(s.planned_at):%H:%M}",
            "procedure": s.procedure,
            "patient": str(s.patient),
            "status": s.status,
        }
        for s in qs.select_related("room", "patient")
    ]
