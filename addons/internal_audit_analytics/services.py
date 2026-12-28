"""RG01 a run covers the posted entries of its period (closing entries excluded) and replaces the anomalies
of a previous run of the same period that are still open; RG02 each active test applies its own parameters
(threshold, window, count); RG03 Benford: first-digit distribution compared with log10(1 + 1/d), flagged when
the mean absolute deviation exceeds P01 (‰); RG04 an anomaly is closed only with a justification, or escalated
into a finding of an audit in fieldwork (module 122)."""

from __future__ import annotations

import datetime as dt
import math
from collections import Counter, defaultdict
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting
from omni.vertical import require

from .models import AnalyticRun, AnalyticTest, Anomaly

M = "internal_audit_analytics"
ZERO = Decimal("0")
CASH_PREFIXES = ("52", "53", "57", "512", "530")


def _p(key, entity_id):
    return get_setting(M, key, entity=entity_id)


def _lines(entity_id: int, start: dt.date, end: dt.date) -> list[dict]:
    from modules.accounting.models import JournalEntry, JournalLine

    qs = (
        JournalLine.objects.filter(
            entry__entity_id=entity_id, entry__state=JournalEntry.State.POSTED, entry__date__range=(start, end)
        )
        .exclude(entry__kind__in=[JournalEntry.Kind.CLOSING, JournalEntry.Kind.OPENING])
        .values(
            "entry_id",
            "entry__number",
            "entry__date",
            "entry__posted_at",
            "entry__source",
            "entry__journal__code",
            "account__code",
            "partner_name",
            "partner_ref",
            "debit",
            "credit",
        )
    )
    return [dict(r, amount=r["debit"] or r["credit"]) for r in qs]


def _flag(out, test, rows, why):
    for r in rows:
        out.append(
            Anomaly(
                entity_id=test.entity_id,
                test=test,
                entry_number=r["entry__number"] or "",
                date=r["entry__date"],
                account=r["account__code"],
                partner=r["partner_name"] or r["partner_ref"] or "",
                amount=r["amount"],
                description=why,
            )
        )


def _duplicates(test, lines, out):
    groups = defaultdict(list)
    for r in lines:
        if r["partner_name"] or r["partner_ref"]:
            side = "D" if r["debit"] else "C"
            groups[(r["account__code"], r["partner_name"] or r["partner_ref"], side, r["amount"])].append(r)
    for (acc, partner, _side, amount), rows in groups.items():
        rows.sort(key=lambda r: r["entry__date"])
        entries = {r["entry_id"] for r in rows}
        if len(entries) > 1 and (rows[-1]["entry__date"] - rows[0]["entry__date"]).days <= test.days:
            _flag(
                out,
                test,
                rows,
                _("Same amount %(a)s on %(c)s for %(p)s within %(d)s days.")
                % {"a": amount, "c": acc, "p": partner, "d": test.days},
            )


def _split(test, lines, out):
    groups = defaultdict(list)
    for r in lines:
        if r["credit"] and r["account__code"].startswith(("40", "52", "57")) and r["credit"] < test.threshold:
            groups[r["partner_name"] or r["partner_ref"]].append(r)
    groups.pop("", None)
    for partner, rows in groups.items():
        rows.sort(key=lambda r: r["entry__date"])
        for i, first in enumerate(rows):
            window = [r for r in rows[i:] if (r["entry__date"] - first["entry__date"]).days <= test.days]
            if len(window) >= test.count and sum(r["credit"] for r in window) >= test.threshold:
                _flag(
                    out,
                    test,
                    window,
                    _("%(n)s payments to %(p)s, each under %(t)s, total %(s)s in %(d)s days.")
                    % {
                        "n": len(window),
                        "p": partner,
                        "t": test.threshold,
                        "s": sum(r["credit"] for r in window),
                        "d": test.days,
                    },
                )
                break


def _out_of_period(test, lines, out):
    rows = [
        r
        for r in lines
        if r["entry__posted_at"]
        and (timezone.localtime(r["entry__posted_at"]).date() - r["entry__date"]).days > test.days
    ]
    _flag(out, test, rows, _("Posted more than %(d)s days after its date.") % {"d": test.days})


def _weekend(test, lines, out):
    _flag(out, test, [r for r in lines if r["entry__date"].weekday() >= 5], _("Dated on a week-end."))


def _round(test, lines, out):
    rows = [r for r in lines if r["amount"] >= test.threshold and r["amount"] % 1000 == 0]
    _flag(out, test, rows, _("Round amount of %(t)s or more.") % {"t": test.threshold})


def _large(test, lines, out):
    _flag(
        out, test, [r for r in lines if r["amount"] >= test.threshold], _("Amount above %(t)s.") % {"t": test.threshold}
    )


def _rare(test, lines, out):
    uses = Counter(r["account__code"] for r in lines)
    _flag(
        out,
        test,
        [r for r in lines if uses[r["account__code"]] < test.count],
        _("Account used fewer than %(n)s times in the period.") % {"n": test.count},
    )


def _manual_cash(test, lines, out):
    rows = [
        r
        for r in lines
        if not r["entry__source"] and r["account__code"].startswith(CASH_PREFIXES) and r["amount"] >= test.threshold
    ]
    _flag(out, test, rows, _("Manual entry on a cash or bank account."))


def benford(amounts) -> dict:
    """RG03 first-digit frequencies against Benford's law; MAD in per mille."""
    digits = [int(str(a).lstrip("0.")[0]) for a in amounts if a and a >= 10]
    n = len(digits)
    counts = Counter(digits)
    rows, mad = [], 0.0
    for d in range(1, 10):
        expected = math.log10(1 + 1 / d)
        observed = counts[d] / n if n else 0.0
        mad += abs(observed - expected)
        rows.append({"digit": d, "expected": round(expected * 100, 1), "observed": round(observed * 100, 1)})
    return {"count": n, "rows": rows, "mad": round(mad / 9 * 1000, 1)}


def _benford(test, lines, out):
    result = benford([r["amount"] for r in lines])
    limit = float(_p("benford.max_mad", test.entity_id) or 15)
    if result["count"] >= int(_p("benford.min_count", test.entity_id) or 100) and result["mad"] > limit:
        worst = max(result["rows"], key=lambda r: r["observed"] - r["expected"])
        rows = [r for r in lines if r["amount"] >= 10 and str(r["amount"]).lstrip("0.")[0] == str(worst["digit"])]
        _flag(
            out,
            test,
            rows[:50],
            _("Distribution of first digits far from Benford (MAD %(m)s ‰); digit %(d)s over-represented.")
            % {"m": result["mad"], "d": worst["digit"]},
        )


TESTS = {
    "duplicates": _duplicates,
    "split": _split,
    "out_of_period": _out_of_period,
    "weekend": _weekend,
    "round": _round,
    "large": _large,
    "rare_account": _rare,
    "manual_cash": _manual_cash,
    "benford": _benford,
}


@transaction.atomic
def execute(run: AnalyticRun, actor, data=None) -> dict:
    """A01 run the active tests on the period (RG01, RG02)."""
    ensure_perm(actor, f"{M}.change_analyticrun", entity_id=run.entity_id)
    require(run.start <= run.end, "RG01", _("The end is before the start."))
    lines = _lines(run.entity_id, run.start, run.end)
    run.items.filter(status="open").delete()
    found, summary = [], {}
    for test in AnalyticTest.objects.filter(entity_id=run.entity_id, is_active=True):
        before = len(found)
        TESTS[test.kind](test, lines, found)
        summary[test.code] = len(found) - before
    for a in found:
        a.run = run
        a.created_by = actor
    Anomaly.objects.bulk_create(found)
    run.entries = len({r["entry_id"] for r in lines})
    run.anomalies = run.items.count()
    run.summary = summary | {"benford": benford([r["amount"] for r in lines])}
    run.ran_at = timezone.now()
    run.save(update_fields=["entries", "anomalies", "summary", "ran_at", "updated_at"])
    return {"entries": run.entries, "anomalies": run.anomalies, "by_test": summary}


def guard_justify(a: Anomaly, actor, data) -> None:
    text = (data.get("justification") or a.justification or "").strip()
    require(bool(text), "RG04", _("Give the justification."))
    a.justification = text


def guard_escalate(a: Anomaly, actor, data) -> None:
    """RG04 the anomaly becomes a finding of an audit of the same entity (module 122 service)."""
    from modules.internal_audit.models import Audit
    from modules.internal_audit.services import fieldwork

    audit = Audit.objects.filter(pk=data.get("audit_id"), entity_id=a.entity_id).first()
    require(audit is not None, "RG04", _("Choose the audit that receives the finding."))
    f = fieldwork.add_finding(
        actor=actor,
        audit=audit,
        title=f"{a.test.name} — {a.entry_number}",
        severity={"high": "major"}.get(a.test.severity, "minor"),
        condition=f"{a.description}\n{a.date} · {a.account} · {a.partner} · {a.amount}",
        criteria=_("Journal entry analytics (test %(t)s)") % {"t": a.test.code},
    )
    a.finding_ref = f"{audit.number} {f.ref}"
