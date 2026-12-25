"""Rules of the anti-money-laundering pack and its public interface.

Business modules (98 Money transfer, 66 Microfinance…) call `check_operation` before executing a
customer operation; they never read the pack's tables. Rules RG01–RG08 (docs/MODULE.md).
"""
from __future__ import annotations

import datetime as dt
import re
import unicodedata
from decimal import Decimal
from difflib import SequenceMatcher
from typing import Any

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting
from omni.sector import RuleError, assign_number, emit, transition

from .models import (KYC_ORDER, Alert, CountryRisk, CustomerDueDiligence, DeclarationBatch, Operation, Watchlist,
                     WatchlistEntry)

M = "compliance_aml"


def _p(key: str, entity_id: int) -> Any:
    return get_setting(M, key, entity=entity_id)


def normalize(name: str) -> str:
    """Lower case, no accents or punctuation, words sorted (word order differs between lists)."""
    text = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode().lower()
    return " ".join(sorted(re.findall(r"[a-z0-9]+", text)))


def similarity(a: str, b: str) -> int:
    return round(SequenceMatcher(None, normalize(a), normalize(b)).ratio() * 100)


def screen_name(*, entity_id: int, name: str, kinds: tuple[str, ...] = ("sanctions", "pep", "internal")) -> list[dict]:
    """RG01 — entries of the active watchlists whose name or alias scores ≥ P06."""
    threshold = int(_p("screening.match_score", entity_id))
    out = []
    entries = WatchlistEntry.objects.filter(entity_id=entity_id, watchlist__is_active=True,
                                            watchlist__kind__in=kinds).select_related("watchlist")
    for e in entries:
        score = max([similarity(name, e.name)] + [similarity(name, a) for a in e.aliases or []])
        if score >= threshold:
            out.append({"entry_id": e.pk, "name": e.name, "list": e.watchlist.code, "kind": e.watchlist.kind,
                        "score": score})
    return sorted(out, key=lambda m: -m["score"])


def kyc_level_for(*, entity_id: int, amount: Decimal, risk: str = "low", is_pep: bool = False) -> str:
    """RG02 — level required: enhanced for PEP, high risk or amount ≥ P02; simplified ≤ P03."""
    amount = Decimal(str(amount))
    if is_pep or risk == "high" or amount >= Decimal(str(_p("threshold.kyc_enhanced", entity_id))):
        return "enhanced"
    if amount <= Decimal(str(_p("threshold.kyc_simplified", entity_id))) and risk == "low":
        return "simplified"
    return "standard"


def open_alert(*, entity_id: int, kind: str, contact_id, details: dict, operation: Operation | None = None,
               score: int = 0) -> Alert:
    alert = Alert(entity_id=entity_id, kind=kind, contact_id=contact_id, operation=operation, details=details,
                  score=score)
    assign_number(alert, name=f"{M}.alert", pattern="LBC-{YYYY}-{SEQ:5}")
    alert.save()
    emit("aml.alert.opened", alert, kind=kind)
    return alert


@transaction.atomic
def check_operation(*, entity_id: int, contact_id, contact_name: str, amount: Decimal, currency: str,
                    is_cash: bool = True, source: str = "", on: dt.date | None = None) -> dict:
    """Public interface — controls an operation before execution and logs it.

    Returns {"allowed", "required_kyc", "alerts": [numbers], "reasons": [...]}. Blocking rules: RG01
    (watchlist match), RG05 (due diligence below the required level or expired document).
    Non-blocking alerts: RG03 (cash ≥ P01), RG04 (structuring in the P04 window), RG02 (PEP).
    """
    on = on or timezone.localdate()
    amount = Decimal(str(amount))
    cdd = CustomerDueDiligence.objects.filter(entity_id=entity_id, contact_id=contact_id).first()
    op = Operation.objects.create(entity_id=entity_id, contact_id=contact_id, date=on, amount=amount,
                                  currency=currency, is_cash=is_cash, source=source)
    alerts: list[Alert] = []
    reasons: list[str] = []
    blocked = False

    matches = screen_name(entity_id=entity_id, name=contact_name, kinds=("sanctions", "internal"))
    if matches:                                                         # RG01
        blocked = True
        reasons.append("RG01")
        alerts.append(open_alert(entity_id=entity_id, kind="sanctions", contact_id=contact_id, operation=op,
                                 details={"matches": matches}, score=matches[0]["score"]))
    pep = bool(cdd and cdd.is_pep) or bool(screen_name(entity_id=entity_id, name=contact_name, kinds=("pep",)))
    if pep and not (cdd and cdd.is_pep):                                # RG02
        alerts.append(open_alert(entity_id=entity_id, kind="pep", contact_id=contact_id, operation=op,
                                 details={"name": contact_name}))
    country = country_level(entity_id, cdd.country) if cdd and cdd.country else ""
    if country:                                                         # RG09
        alerts.append(open_alert(entity_id=entity_id, kind="country", contact_id=contact_id, operation=op,
                                 details={"country": cdd.country, "level": country}))
    required = kyc_level_for(entity_id=entity_id, amount=amount, risk="high" if country == "high" else
                             (cdd.risk if cdd else "low"), is_pep=pep)
    level = cdd.level if cdd else "none"
    expired = bool(cdd and cdd.id_document_expires_on and cdd.id_document_expires_on < on)
    if cdd and cdd.next_review_on and cdd.next_review_on < on and _p("review.block_overdue", entity_id):
        expired = True                                                  # RG10 review overdue
    if KYC_ORDER[level] < KYC_ORDER[required] or expired:              # RG05
        blocked = True
        reasons.append("RG05")
        alerts.append(open_alert(entity_id=entity_id, kind="kyc", contact_id=contact_id, operation=op,
                                 details={"required": required, "current": level, "document_expired": expired}))
    threshold = Decimal(str(_p("threshold.cash_declaration", entity_id)))
    if is_cash and amount >= threshold:                                 # RG03
        reasons.append("RG03")
        alerts.append(open_alert(entity_id=entity_id, kind="threshold", contact_id=contact_id, operation=op,
                                 details={"amount": str(amount), "threshold": str(threshold)}))
    elif is_cash:                                                       # RG04
        window = on - dt.timedelta(days=int(_p("structuring.window_days", entity_id)))
        recent = Operation.objects.filter(entity_id=entity_id, contact_id=contact_id, is_cash=True,
                                          date__gt=window, date__lte=on, amount__lt=threshold)
        total = recent.aggregate(s=Sum("amount"))["s"] or Decimal("0")
        if recent.count() >= 2 and total >= threshold * Decimal(str(_p("structuring.ratio", entity_id))):
            reasons.append("RG04")
            alerts.append(open_alert(entity_id=entity_id, kind="structuring", contact_id=contact_id, operation=op,
                                     details={"operations": recent.count(), "total": str(total),
                                              "window_days": int(_p("structuring.window_days", entity_id))}))
    op.allowed = not blocked
    op.save(update_fields=["allowed"])
    return {"allowed": not blocked, "required_kyc": required, "alerts": [a.number for a in alerts],
            "reasons": reasons, "operation_id": op.pk}


# ── Alert life cycle (open → reviewing → reported | dismissed) ────────────────────────────────

def start_review(alert: Alert, *, actor) -> Alert:
    ensure_perm(actor, f"{M}.review_alert", entity_id=alert.entity_id)
    transition(alert, "reviewing", allowed=("open",), action="review")
    alert.reviewed_by, alert.reviewed_at = actor, timezone.now()
    alert.save()
    audit.log(actor=actor, action="aml.review", obj=alert)
    return alert


def _decide(alert: Alert, actor, to: str, note: str) -> None:
    if not (note or "").strip():
        raise RuleError("RG06", _("The decision must be justified."), "decision_note")
    if alert.reviewed_by_id == getattr(actor, "pk", None):          # RG07 separation of duties
        raise RuleError("RG07", _("The person who reviewed the alert cannot decide it."))
    transition(alert, to, allowed=("reviewing",), action=to)
    alert.decided_by, alert.decided_at, alert.decision_note = actor, timezone.now(), note


def report(alert: Alert, *, actor, decision_note: str = "", report_reference: str = "") -> Alert:
    """RG08 — suspicious transaction report to the financial intelligence unit; the customer is never told."""
    ensure_perm(actor, f"{M}.report_alert", entity_id=alert.entity_id)
    _decide(alert, actor, "reported", decision_note)
    alert.report_reference = report_reference
    alert.save()
    audit.log(actor=actor, action="aml.report", obj=alert, data={"reference": report_reference})
    emit("aml.alert.reported", alert)
    return alert


def dismiss(alert: Alert, *, actor, decision_note: str = "") -> Alert:
    ensure_perm(actor, f"{M}.report_alert", entity_id=alert.entity_id)
    _decide(alert, actor, "dismissed", decision_note)
    alert.save()
    audit.log(actor=actor, action="aml.dismiss", obj=alert)
    emit("aml.alert.dismissed", alert)
    return alert


def install_defaults(entity) -> int:
    """Idempotent: the internal list exists in every entity (official lists are imported)."""
    _, created = Watchlist.objects.get_or_create(entity=entity, code="internal",
                                                 defaults={"name": "Liste interne", "kind": "internal"})
    return int(created)



# ── v0.2: country risk, customer rating and review, declarations ────────────────────────────────
def country_level(entity_id: int, country: str) -> str:
    """RG09 — "high", "increased" or "" for a country."""
    c = CountryRisk.objects.filter(entity_id=entity_id, country=(country or "").upper()).first()
    return c.level if c else ""


def rate_customer(cdd: CustomerDueDiligence, *, actor) -> CustomerDueDiligence:
    """RG10 — risk score from the factors (PEP 40, high-risk country 40, increased-monitoring country 20, cash-
    intensive activity 20, relationship without meeting 15); low < 30 ≤ medium < 60 ≤ high. The next review
    falls after P08 / P09 / P10 months according to the risk; the level is raised to what the risk requires."""
    ensure_perm(actor, f"{M}.manage_customer", entity_id=cdd.entity_id)
    level = country_level(cdd.entity_id, cdd.country)
    score = (40 if cdd.is_pep else 0) + {"high": 40, "increased": 20}.get(level, 0) + \
        (20 if cdd.cash_intensive else 0) + (15 if cdd.non_face_to_face else 0)
    cdd.score = score
    cdd.risk = "high" if score >= 60 else "medium" if score >= 30 else "low"
    months = int(_p({"high": "review.high_months", "medium": "review.medium_months",
                     "low": "review.low_months"}[cdd.risk], cdd.entity_id))
    from omni.vertical import add_months
    cdd.verified_on = timezone.localdate()
    cdd.verified_by = actor
    cdd.next_review_on = add_months(cdd.verified_on, months)
    needed = "enhanced" if cdd.risk == "high" or cdd.is_pep else "standard"
    if KYC_ORDER[cdd.level] < KYC_ORDER[needed]:
        if needed == "enhanced" and not (cdd.funds_origin and cdd.beneficial_owners):
            raise RuleError("RG10", _("Enhanced due diligence needs the origin of funds and the beneficial owners."),
                            "funds_origin")
        cdd.level = needed
    cdd.save()
    audit.log(actor=actor, action="aml.rate", obj=cdd, data={"score": score, "risk": cdd.risk})
    return cdd


def reviews_due(*, entity_id: int, on: dt.date | None = None, within_days: int = 30) -> list[dict]:
    """R01 — customer files whose review is due within the window or overdue."""
    on = on or timezone.localdate()
    qs = CustomerDueDiligence.objects.filter(entity_id=entity_id, next_review_on__lte=on + dt.timedelta(
        days=within_days)).select_related("contact").order_by("next_review_on")
    return [{"contact": str(c.contact), "risk": c.risk, "next_review_on": c.next_review_on,
             "overdue": c.next_review_on < on} for c in qs]


def alert_statistics(*, entity_id: int, year: int) -> list[dict]:
    """R02 — alerts of the year per kind and outcome."""
    from django.db.models import Count
    return list(Alert.objects.filter(entity_id=entity_id, created_at__year=year).values("kind", "state").annotate(
        n=Count("id")).order_by("kind", "state"))


def retention_due(*, entity_id: int, on: dt.date | None = None) -> int:
    """R03 — operations older than the retention period P07 (they may be purged; nothing is deleted here)."""
    on = on or timezone.localdate()
    limit = on.replace(year=on.year - int(_p("retention.years", entity_id)))
    return Operation.objects.filter(entity_id=entity_id, date__lt=limit).count()


@transaction.atomic
def prepare_batch(batch: DeclarationBatch, *, actor) -> DeclarationBatch:
    """RG11 — the batch takes the cash-threshold alerts of its period not declared yet."""
    ensure_perm(actor, f"{M}.report_alert", entity_id=batch.entity_id)
    if batch.state != "draft":
        raise RuleError("RG11", _("The batch is submitted."))
    if batch.end < batch.start:
        raise RuleError("RG11", _("The period ends before it starts."), "end")
    Alert.objects.filter(batch=batch).update(batch=None)
    qs = Alert.objects.filter(entity_id=batch.entity_id, kind="threshold", batch__isnull=True,
                              operation__date__range=(batch.start, batch.end))
    qs.update(batch=batch)
    batch.count = batch.alerts.count()
    batch.total = batch.alerts.aggregate(s=Sum("operation__amount"))["s"] or Decimal("0")
    if not batch.number:
        assign_number(batch, name="aml_batch", pattern="DEC-{YYYY}-{SEQ:4}", on=batch.end)
    batch.save()
    return batch


def submit_batch(batch: DeclarationBatch, *, actor, reference: str = "") -> DeclarationBatch:
    """RG11 — submitted with the unit's reference by someone who did not prepare it."""
    ensure_perm(actor, f"{M}.report_alert", entity_id=batch.entity_id)
    if batch.state != "draft" or not batch.count:
        raise RuleError("RG11", _("Prepare a batch with operations first."))
    if batch.created_by_id == getattr(actor, "pk", None):
        raise RuleError("RG07", _("The person who prepared the batch cannot submit it."))
    if not (reference or "").strip():
        raise RuleError("RG11", _("Give the filing reference."), "reference")
    batch.state, batch.reference, batch.submitted_by = "submitted", reference.strip()[:60], actor
    batch.save(update_fields=["state", "reference", "submitted_by"])
    audit.log(actor=actor, action="aml.batch", obj=batch, data={"reference": batch.reference})
    return batch
