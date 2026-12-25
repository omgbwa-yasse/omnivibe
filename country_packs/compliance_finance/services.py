"""Public interface of the financial compliance pack (pure functions + the entity's scale).

RG01 classification by days past due; RG02 provision = outstanding × class rate; RG03 effective
annual rate (TEG) = annualised internal rate of return of the cash flows, fees included;
RG04 TEG ≤ usury rate of the category in force (table, else P01); RG05 prudential ratios against their norms;
RG06 portfolio at risk; RG07 prudential statement validated by another person, then filed; RG08 a restructured
loan is classed at least P07; RG09 retained guarantees reduce the provision base (P08).
"""
from __future__ import annotations

import datetime as dt
from decimal import ROUND_HALF_UP, Decimal

from django.utils.translation import gettext as _

from omni.core.settings import get_setting
from omni.sector import RuleError

from django.db import transaction
from django.utils import timezone

from omni.core.permissions import ensure_perm

from .models import LoanClass, PrudentialLine, PrudentialNorm, PrudentialReport, UsuryRate

M = "compliance_finance"
CENT = Decimal("0.01")

# Starting scale, inspired by the usual CEMAC/UEMOA practice; every value is editable per entity.
DEFAULT_SCALE = [
    ("performing", "Créance saine", 0, 0, "0", False),
    ("watch", "Créance sous surveillance", 1, 30, "0", False),
    ("doubtful_1", "Douteuse (31 à 90 jours)", 31, 90, "25", True),
    ("doubtful_2", "Douteuse (91 à 180 jours)", 91, 180, "50", True),
    ("doubtful_3", "Douteuse (181 à 360 jours)", 181, 360, "75", True),
    ("loss", "Compromise (plus de 360 jours)", 361, None, "100", True),
]


DEFAULT_NORMS = [
    ("solvency", "Solvabilité (fonds propres / risques pondérés)", "min", "10", "Fonds propres nets", "Risques pondérés"),
    ("liquidity", "Liquidité (actifs à court terme / passifs à court terme)", "min", "100", "Actifs liquides",
     "Passifs exigibles à court terme"),
    ("transformation", "Transformation (ressources longues / emplois longs)", "min", "50", "Ressources > 1 an",
     "Emplois > 1 an"),
    ("single_exposure", "Division des risques (plus gros débiteur / fonds propres)", "max", "15",
     "Encours du plus gros débiteur", "Fonds propres nets"),
    ("insiders", "Prêts aux dirigeants et administrateurs / fonds propres", "max", "20", "Encours des initiés",
     "Fonds propres nets"),
    ("fixed_assets", "Couverture des immobilisations par les fonds propres", "min", "100", "Fonds propres nets",
     "Immobilisations nettes"),
]


def install_defaults(entity) -> int:
    created = 0
    for i, (code, name, kind, limit, num, den) in enumerate(DEFAULT_NORMS):
        _o, new = PrudentialNorm.objects.get_or_create(entity=entity, code=code, defaults=dict(
            name=name, kind=kind, limit=Decimal(limit), numerator=num, denominator=den, order=i))
        created += new
    for i, (code, name, lo, hi, rate, npl) in enumerate(DEFAULT_SCALE):
        _obj, new = LoanClass.objects.get_or_create(
            entity=entity, code=code, defaults=dict(name=name, min_days=lo, max_days=hi,
                                                    provision_rate=Decimal(rate), is_non_performing=npl, order=i))
        created += new
    return created


def classify_loan(*, entity_id: int, days_past_due: int, outstanding: Decimal, restructured: bool = False,
                  guarantees: Decimal = Decimal("0")) -> dict:
    """RG01–RG02 — class, provision rate and provision amount of one loan. RG08 a restructured loan is classed at
    least in the class P07; RG09 with P08, the retained value of guarantees is deducted from the provision base."""
    classes = list(LoanClass.objects.filter(entity_id=entity_id).order_by("min_days"))
    floor = get_setting(M, "restructured.min_class", entity=entity_id) if restructured else ""
    floor_days = next((c.min_days for c in classes if c.code == floor), 0)
    days = max(days_past_due, floor_days)
    base = Decimal(outstanding)
    if get_setting(M, "provision.deduct_guarantees", entity=entity_id):
        base = max(base - Decimal(guarantees), Decimal("0"))
    for c in classes:
        if days >= c.min_days and (c.max_days is None or days <= c.max_days):
            provision = (base * c.provision_rate / 100).quantize(CENT, ROUND_HALF_UP)
            return {"class": c.code, "name": c.name, "rate": c.provision_rate, "provision": provision,
                    "non_performing": c.is_non_performing}
    raise RuleError("RG01", _("The classification scale does not cover %(d)s days.") % {"d": days_past_due})


def _npv(rate: float, flows: list[tuple[float, float]]) -> float:
    return sum(amount / (1 + rate) ** years for years, amount in flows)


def effective_annual_rate(*, disbursed_on: dt.date, net_amount: Decimal,
                          repayments: list[tuple[dt.date, Decimal]]) -> Decimal:
    """RG03 — TEG in % (actuarial, 365-day year): the rate that zeroes the net present value of
    the amount actually received (principal − fees) and every repayment (principal + interest)."""
    flows = [(0.0, -float(net_amount))] + [((d - disbursed_on).days / 365, float(a)) for d, a in repayments]
    lo, hi = -0.99, 10.0
    for _i in range(200):                    # bisection: NPV decreases with the rate
        mid = (lo + hi) / 2
        if _npv(mid, flows) > 0:
            lo = mid
        else:
            hi = mid
    return (Decimal(str(mid)) * 100).quantize(CENT, ROUND_HALF_UP)


def usury_rate(*, entity_id: int, category: str = "all", on: dt.date | None = None) -> Decimal:
    """RG04 — rate in force at a date for the category (else the general one, else P01)."""
    on = on or timezone.localdate()
    for cat in (category, "all"):
        r = UsuryRate.objects.filter(entity_id=entity_id, category=cat, valid_from__lte=on).order_by(
            "-valid_from").first()
        if r:
            return r.rate
    return Decimal(str(get_setting(M, "usury.annual_rate", entity=entity_id)))


def check_usury(*, entity_id: int, rate: Decimal, category: str = "all", on: dt.date | None = None) -> dict:
    """RG04 — raises when the TEG exceeds the usury rate and blocking is on (P02)."""
    cap = usury_rate(entity_id=entity_id, category=category, on=on)
    ok = Decimal(rate) <= cap
    if not ok and get_setting(M, "usury.block", entity=entity_id):
        raise RuleError("RG04", _("Effective rate %(r)s %% above the usury rate %(c)s %%.") % {"r": rate, "c": cap})
    return {"ok": ok, "cap": cap, "rate": Decimal(rate)}


def prudential_ratios(*, entity_id: int, equity: Decimal, risk_weighted_assets: Decimal, liquid_assets: Decimal,
                      short_term_liabilities: Decimal, largest_exposure: Decimal) -> list[dict]:
    """RG05 — ratios in %, with their limit and whether they comply."""
    def pct(a, b):
        return (Decimal(a) / Decimal(b) * 100).quantize(CENT, ROUND_HALF_UP) if Decimal(b) else Decimal("0")

    def p(key):
        return Decimal(str(get_setting(M, key, entity=entity_id)))
    rows = [
        ("solvency", pct(equity, risk_weighted_assets), p("ratio.min_solvency"), "min"),
        ("liquidity", pct(liquid_assets, short_term_liabilities), p("ratio.min_liquidity"), "min"),
        ("single_exposure", pct(largest_exposure, equity), p("ratio.max_single_exposure"), "max"),
    ]
    return [{"ratio": n, "value": v, "limit": lim, "complies": v >= lim if kind == "min" else v <= lim}
            for n, v, lim, kind in rows]


def portfolio_at_risk(*, entity_id: int, loans: list[tuple[int, Decimal]]) -> dict:
    """RG06 — PAR n: share of outstanding with ≥ n days past due (n = P06); loans = (days, outstanding)."""
    n = int(get_setting(M, "par.alert_days", entity=entity_id))
    total = sum((Decimal(o) for _d, o in loans), Decimal("0"))
    at_risk = sum((Decimal(o) for d, o in loans if d >= n), Decimal("0"))
    return {"days": n, "outstanding": total, "at_risk": at_risk,
            "rate": (at_risk / total * 100).quantize(CENT, ROUND_HALF_UP) if total else Decimal("0")}



# ── Prudential statements (RG05, RG07) ──────────────────────────────────────────────────────────
def _pct(a, b) -> Decimal:
    return (Decimal(a) / Decimal(b) * 100).quantize(CENT, ROUND_HALF_UP) if Decimal(b) else Decimal("0")


@transaction.atomic
def compute_report(report: PrudentialReport, *, actor, values: dict) -> PrudentialReport:
    """RG05 — values = {norm code: (numerator, denominator)}; each active norm gets its line, compared with its
    limit; the statement complies when every line does."""
    ensure_perm(actor, f"{M}.change_prudentialreport", entity_id=report.entity_id)
    if report.state != "draft":
        raise RuleError("RG07", _("A validated statement is not recomputed."))
    report.lines.all().delete()
    ok = True
    for n in PrudentialNorm.objects.filter(entity_id=report.entity_id, is_active=True):
        num, den = values.get(n.code, (0, 0))
        v = _pct(num, den)
        complies = v >= n.limit if n.kind == "min" else v <= n.limit
        ok = ok and complies
        PrudentialLine.objects.create(entity_id=report.entity_id, report=report, norm=n, numerator_value=num,
                                      denominator_value=den, value=v, limit=n.limit, complies=complies,
                                      created_by=actor)
    report.complies = ok
    report.save(update_fields=["complies"])
    return report


def validate_report(report: PrudentialReport, *, actor) -> PrudentialReport:
    """RG07 — validated by someone other than the preparer, once every active norm has a line."""
    ensure_perm(actor, f"{M}.validate_prudentialreport", entity_id=report.entity_id)
    if report.state != "draft":
        raise RuleError("RG07", _("Already validated."))
    if report.created_by_id == getattr(actor, "pk", None):
        raise RuleError("RG07", _("The person who prepared the statement cannot validate it."))
    missing = PrudentialNorm.objects.filter(entity_id=report.entity_id, is_active=True).exclude(
        pk__in=report.lines.values("norm_id"))
    if missing.exists():
        raise RuleError("RG07", _("Compute the statement first."))
    report.state, report.validated_by = "validated", actor
    report.save(update_fields=["state", "validated_by"])
    return report


def file_report(report: PrudentialReport, *, actor, reference: str = "") -> PrudentialReport:
    """RG07 — filed with the supervisor's reference."""
    ensure_perm(actor, f"{M}.validate_prudentialreport", entity_id=report.entity_id)
    if report.state != "validated":
        raise RuleError("RG07", _("Validate the statement first."))
    if not (reference or "").strip():
        raise RuleError("RG07", _("Give the filing reference."), "filing_reference")
    report.state, report.filing_reference = "filed", reference.strip()[:80]
    report.save(update_fields=["state", "filing_reference"])
    return report
