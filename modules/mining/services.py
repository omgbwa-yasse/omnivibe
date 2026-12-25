"""Rules of module 85 (RG01–RG10)."""
from __future__ import annotations

import datetime as dt
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.db.models import Q, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting
from omni.vertical import assign_number, bill, emit, payload, require

from .models import Blast, EnvReading, MagazineEntry, Production, Site, Ticket, Title

M = "mining"
ZERO = Decimal("0")
LIMITS = {"dust": "env.max_dust", "noise": "env.max_noise", "vibration": "env.max_vibration",
          "turbidity": "env.max_turbidity"}


def _p(key, e):
    return get_setting(M, key, entity=e)


def _title_valid(site: Site, day: dt.date) -> Title:
    t = site.title
    require(t.valid_from <= day <= t.valid_to, "RG01", _("The title %(n)s is not valid on %(d)s.")
            % {"n": t.number, "d": day})
    return t


def extracted(title: Title, year: int) -> Decimal:
    return Production.objects.filter(site__title=title, date__year=year).aggregate(s=Sum("quantity"))["s"] or ZERO


def validate_production(p: Production) -> None:
    """RG01 production only under a valid title; RG02 the annual authorised tonnage is not exceeded."""
    t = _title_valid(p.site, p.date)
    if t.annual_cap_t and not p.pk:
        require(extracted(t, p.date.year) + p.quantity <= t.annual_cap_t, "RG02",
                _("Authorised annual tonnage (%(c)s t) exceeded.") % {"c": t.annual_cap_t}, "quantity")


# ── Explosives ──────────────────────────────────────────────────────────────────────────────────
def magazine_stock(explosive) -> Decimal:
    s = MagazineEntry.objects.filter(explosive=explosive).aggregate(
        i=Sum("quantity", filter=Q(kind__in=["receipt", "return"])),
        o=Sum("quantity", filter=Q(kind__in=["issue", "destroyed"])))
    return (s["i"] or ZERO) - (s["o"] or ZERO)


def validate_magazine(e: MagazineEntry) -> None:
    """RG03 the register never goes negative; an issue names the blast and the licensed shot-firer;
    entries are never modified afterwards (corrections are new lines)."""
    require(not e.pk, "RG03", _("The explosives register cannot be modified."))
    require(e.quantity > 0, "RG03", _("Positive quantity."), "quantity")
    if e.kind in ("issue", "destroyed"):
        require(e.quantity <= magazine_stock(e.explosive), "RG03",
                _("Only %(q)s in the magazine.") % {"q": magazine_stock(e.explosive)}, "quantity")
    if e.kind in ("issue", "return"):
        require(e.blast_id and e.blaster, "RG03", _("Give the blast and the shot-firer."), "blast")
    if e.kind == "return":
        issued = MagazineEntry.objects.filter(blast=e.blast, explosive=e.explosive, kind="issue") \
            .aggregate(s=Sum("quantity"))["s"] or ZERO
        back = MagazineEntry.objects.filter(blast=e.blast, explosive=e.explosive, kind="return") \
            .aggregate(s=Sum("quantity"))["s"] or ZERO
        require(back + e.quantity <= issued, "RG03", _("More returned than issued."), "quantity")


def guard_fire(b: Blast, actor, data) -> None:
    """RG04 firing under a valid title, with explosives issued for this blast."""
    _title_valid(b.site, timezone.localdate())
    require(b.magazine.filter(kind="issue").exists(), "RG04", _("No explosives issued for this blast."))
    b.misfires = int(data.get("misfires", 0))


def blast_balance(b: Blast, actor=None, data=None) -> list[dict]:
    """Per explosive: issued, returned, consumed (= issued − returned)."""
    out = {}
    for e in b.magazine.select_related("explosive"):
        r = out.setdefault(e.explosive.code, {"explosive": e.explosive.code, "issued": ZERO, "returned": ZERO})
        r["issued" if e.kind == "issue" else "returned"] += e.quantity
    for r in out.values():
        r["consumed"] = r["issued"] - r["returned"]
    return list(out.values())


def guard_reconcile(b: Blast, actor, data) -> None:
    """RG05 reconciliation: every unused explosive returned (the declared consumption matches the balance);
    misfires must be cleared before reconciling (P05)."""
    declared = {k: Decimal(str(v)) for k, v in (data.get("consumed") or {}).items()}
    for row in blast_balance(b):
        require(declared.get(row["explosive"]) == row["consumed"], "RG05",
                _("Unreconciled %(e)s: register says %(c)s consumed.") % {"e": row["explosive"], "c": row["consumed"]})
    require(not b.misfires or data.get("misfires_cleared"), "RG05", _("Misfires must be cleared and recorded."))


# ── Weighbridge, sales, royalties ───────────────────────────────────────────────────────────────
def max_load(entity_id: int, axles: int) -> Decimal:
    """Maximum gross weight per axle count (CEMAC axle-load rules; P04 grid)."""
    grid = {int(k): Decimal(str(v)) for k, v in dict(_p("weighbridge.max_gross_by_axles", entity_id)).items()}
    return grid.get(axles, max(grid.values()))


@transaction.atomic
def validate_ticket(t: Ticket) -> None:
    """F06 weighbridge. RG06 net = gross − tare > 0; RG07 overloaded trucks do not leave (gross above the axle
    limit); RG01 valid title; price from the material, royalty ad valorem or per unit (RG08)."""
    if t.pk:
        return
    now = timezone.now()
    _title_valid(t.site, now.date())
    t.net_t = t.gross_t - t.tare_t
    require(t.net_t > 0, "RG06", _("Gross weight must exceed the tare."), "gross_t")
    limit = max_load(t.entity_id, t.axles)
    require(t.gross_t <= limit, "RG07", _("Overloaded: %(g)s t for %(l)s t allowed.") % {"g": t.gross_t, "l": limit},
            "gross_t")
    m = t.material
    t.unit_price = m.price
    t.amount = (t.net_t * m.price).quantize(Decimal("1"), ROUND_HALF_UP)
    t.royalty = (t.amount * m.royalty_rate / 100 + t.net_t * m.royalty_per_unit).quantize(Decimal("1"), ROUND_HALF_UP)
    t.at = now
    assign_number(t, module=M, setting="numbering.ticket_pattern", name="ticket", on=now.date())


def invoice_ticket(t: Ticket, actor, data=None) -> Ticket:
    """Invoice the load through module 17 (once)."""
    ensure_perm(actor, f"{M}.add_ticket", entity_id=t.entity_id)
    require(not t.invoice_number, "RG06", _("Already invoiced."))
    inv = bill(entity_id=t.entity_id, customer=t.customer, actor=actor, origin=f"{M}:{t.number}", lines=[
        {"label": f"{t.material.name} — {t.truck} ({t.number})", "quantity": t.net_t, "unit_price": t.unit_price,
         "tax_rate": Decimal(str(_p("sales.tax_rate", t.entity_id)))}])
    Ticket.objects.filter(pk=t.pk).update(invoice_number=inv.number)
    t.invoice_number = inv.number
    return t


def royalties(*, entity_id: int, year: int, month: int) -> dict:
    """R01 monthly royalty return per title and material (RG08) and the rehabilitation provision (RG09:
    P06 per tonne extracted)."""
    rows = Ticket.objects.filter(entity_id=entity_id, at__year=year, at__month=month).values(
        "site__title__number", "material__code").annotate(t=Sum("net_t"), value=Sum("amount"), royalty=Sum("royalty"))
    prod = Production.objects.filter(entity_id=entity_id, date__year=year, date__month=month) \
        .aggregate(s=Sum("quantity"))["s"] or ZERO
    return {"lines": list(rows), "royalty_total": sum((r["royalty"] for r in rows), ZERO),
            "extracted_t": prod,
            "rehabilitation_provision": (prod * Decimal(str(_p("rehabilitation.per_tonne", entity_id)))).quantize(Decimal("1"))}


def validate_reading(r: EnvReading) -> None:
    """RG10 environmental limits (P07–P10): an exceedance is flagged and notified."""
    r.exceeds = r.value > Decimal(str(_p(LIMITS[r.parameter], r.entity_id)))
    if r.exceeds and not r.pk:
        emit("mining.environment.exceedance", {"entity_id": r.entity_id, "site_id": r.site_id,
                                                "parameter": r.parameter, "value": str(r.value)})


def site_dashboard(site: Site, actor=None, data=None) -> dict:
    """R02 site: production vs cap, stock on hand (produced − sold), exceedances this month."""
    year = timezone.localdate().year
    produced = Production.objects.filter(site=site).aggregate(s=Sum("quantity"))["s"] or ZERO
    sold = Ticket.objects.filter(site=site).aggregate(s=Sum("net_t"))["s"] or ZERO
    return {"title": site.title.number, "extracted_this_year": extracted(site.title, year),
            "annual_cap": site.title.annual_cap_t, "stockpile_t": produced - sold,
            "exceedances": site.readings.filter(exceeds=True, at__month=timezone.now().month).count()}
