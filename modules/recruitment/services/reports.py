"""R01–R06 — funnel, delays, sources, offers, jury, quality of hire (docs/02 § 2.6)."""
from __future__ import annotations

import datetime as dt
from collections import Counter, defaultdict

from django.db.models import Count

from modules.hr.models import Contract

from ..models import Application, Evaluation, JobOffer, Opening, Requisition

REPORTS = ("funnel", "delays", "sources", "offers", "jury", "quality")


def _apps(entity_id: int, start: dt.date | None, end: dt.date | None):
    qs = Application.objects.filter(entity_id=entity_id)
    if start:
        qs = qs.filter(created_at__date__gte=start)
    if end:
        qs = qs.filter(created_at__date__lte=end)
    return qs


def funnel(entity_id, start=None, end=None, opening_id=None) -> dict:
    """R01 — applications that reached each stage, pass rate, closed without answer (RG08)."""
    qs = _apps(entity_id, start, end)
    if opening_id:
        qs = qs.filter(opening_id=opening_id)
    rows = []
    for o in Opening.objects.filter(pk__in=qs.values("opening_id")).prefetch_related("stages"):
        mine = qs.filter(opening=o)
        total = mine.count()
        orders = {}
        for a in mine.prefetch_related("moves__to_stage"):
            top = max((m.to_stage.order for m in a.moves.all() if m.to_stage_id), default=0)
            orders[a.pk] = top
        closed = mine.filter(status__in=["rejected", "withdrawn"])
        no_answer = closed.exclude(messages__isnull=False).count()
        for st in o.stages.all():
            n = sum(1 for v in orders.values() if v >= st.order)
            rows.append({"opening": o.title, "stage": st.name, "applications": n,
                         "rate": round(100 * n / total, 1) if total else 0, "closed_without_answer": no_answer})
    return {"columns": ["opening", "stage", "applications", "rate", "closed_without_answer"], "rows": rows}


def delays(entity_id, start=None, end=None) -> dict:
    """R02 — requisition → opening, opening → hire (time to fill), in days."""
    rows = []
    for o in Opening.objects.filter(entity_id=entity_id, published_at__isnull=False).select_related("requisition"):
        hires = o.applications.filter(status="hired").order_by("closed_at")
        first = hires.first()
        rows.append({"opening": o.title, "number": o.number,
                     "requisition_to_opening": (o.created_at - o.requisition.created_at).days
                     if o.requisition_id else "",
                     "time_to_fill": (first.closed_at - o.published_at).days if first else "",
                     "hires": hires.count(), "status": o.status})
    return {"columns": ["number", "opening", "requisition_to_opening", "time_to_fill", "hires", "status"],
            "rows": rows}


def sources(entity_id, start=None, end=None) -> dict:
    """R03 — applications, interviews and hires per source; cost if known."""
    qs = _apps(entity_id, start, end)
    rows = []
    for r in qs.values("source__name", "source__unit_cost").annotate(n=Count("id", distinct=True)):
        src = qs.filter(source__name=r["source__name"])
        hires = src.filter(status="hired").count()
        rows.append({"source": r["source__name"] or "—", "applications": r["n"],
                     "interviews": src.filter(interviews__isnull=False).distinct().count(), "hires": hires,
                     "cost": (r["source__unit_cost"] or 0) * r["n"]})
    return {"columns": ["source", "applications", "interviews", "hires", "cost"], "rows": rows}


def offers(entity_id, start=None, end=None) -> dict:
    """R04 — sent, accepted, declined, acceptance rate, gap to the indicative salary."""
    qs = JobOffer.objects.filter(entity_id=entity_id).exclude(status__in=["draft", "withdrawn"]).select_related(
        "application__opening__requisition")
    c = Counter(o.status for o in qs)
    sent = sum(c[s] for s in ("sent", "accepted", "declined", "expired"))
    gaps = [float(o.salary - o.application.opening.requisition.salary) for o in qs
            if o.application.opening.requisition_id and o.application.opening.requisition.salary]
    rows = [{"sent": sent, "accepted": c["accepted"], "declined": c["declined"], "expired": c["expired"],
             "acceptance_rate": round(100 * c["accepted"] / sent, 1) if sent else 0,
             "average_gap": round(sum(gaps) / len(gaps), 2) if gaps else 0}]
    return {"columns": ["sent", "accepted", "declined", "expired", "acceptance_rate", "average_gap"], "rows": rows}


def jury(entity_id, start=None, end=None) -> dict:
    """R05 — evaluations submitted / expected per evaluator, delay after the interview (days)."""
    stats: dict = defaultdict(lambda: {"expected": 0, "submitted": 0, "delays": []})
    for ev in Evaluation.objects.filter(entity_id=entity_id).select_related("evaluator", "interview"):
        s = stats[ev.evaluator.get_full_name() or ev.evaluator.username]
        s["expected"] += 1
        if ev.submitted_at:
            s["submitted"] += 1
            if ev.interview_id:
                s["delays"].append((ev.submitted_at - ev.interview.starts_at).days)
    rows = [{"evaluator": k, "expected": v["expected"], "submitted": v["submitted"],
             "average_delay": round(sum(v["delays"]) / len(v["delays"]), 1) if v["delays"] else ""}
            for k, v in sorted(stats.items())]
    return {"columns": ["evaluator", "expected", "submitted", "average_delay"], "rows": rows}


def quality(entity_id, start=None, end=None) -> dict:
    """R06 — hires whose probation was confirmed / broken (module 31), share of internal hires."""
    hired = _apps(entity_id, start, end).filter(status="hired")
    emp_ids = [a.employee_id for a in hired if a.employee_id]
    probation = Counter(Contract.objects.filter(employee_id__in=emp_ids).values_list("probation_status", flat=True))
    n = hired.count()
    rows = [{"hires": n, "internal": hired.filter(internal=True).count(),
             "internal_rate": round(100 * hired.filter(internal=True).count() / n, 1) if n else 0,
             "probation_confirmed": probation["confirmed"], "probation_broken": probation["broken"],
             "requisitions_open": Requisition.objects.filter(entity_id=entity_id, status="approved").count()}]
    return {"columns": ["hires", "internal", "internal_rate", "probation_confirmed", "probation_broken",
                        "requisitions_open"], "rows": rows}


def run(name: str, entity_id: int, start=None, end=None, **kw) -> dict:
    return {"funnel": funnel, "delays": delays, "sources": sources, "offers": offers, "jury": jury,
            "quality": quality}[name](entity_id, start, end, **kw)
