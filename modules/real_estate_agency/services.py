"""Rules of module 61 (RG01–RG08)."""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting
from omni.vertical import assign_number, bill, emit, payload, require

from .models import AgentCommission, Deal, Lead, Listing, Mandate, Offer

M = "real_estate_agency"
CENT = Decimal("0.01")


def _p(key, entity_id):
    return get_setting(M, key, entity=entity_id)


def commission_of(mandate: Mandate, price: Decimal) -> Decimal:
    """RG03 commission = price × rate + fixed, capped at P03 % of the price."""
    raw = price * mandate.commission_rate / 100 + mandate.commission_fixed
    cap = price * Decimal(str(_p("commission.max_rate", mandate.entity_id))) / 100
    return min(raw, cap).quantize(CENT, ROUND_HALF_UP)


def validate_mandate(m: Mandate) -> None:
    require(m.commission_rate <= Decimal(str(_p("commission.max_rate", m.entity_id))), "RG03",
            _("Commission rate above the maximum."), "commission_rate")


def guard_activate(m: Mandate, actor, data) -> None:
    """RG01 a mandate is active only with its listing and, if P04, its signed contract."""
    require(hasattr(m, "listing"), "RG01", _("Describe the property (listing) first."))
    if _p("mandate.contract_required", m.entity_id):
        require(m.contract_id is not None, "RG01", _("Link the signed mandate contract."))


def _mandate_open(listing: Listing) -> None:
    m = listing.mandate
    require(m.status in ("active", "under_offer") and m.end_date >= timezone.localdate(), "RG02",
            _("The mandate is not active or has expired."))


def validate_visit(v) -> None:
    _mandate_open(v.listing)


def validate_offer(o: Offer) -> None:
    if not o.pk:
        _mandate_open(o.listing)


def accept_offer(o: Offer, actor, data) -> None:
    """RG04 accepting one offer refuses the others and puts the mandate under offer; creates the deal."""
    _mandate_open(o.listing)
    for other in Offer.objects.filter(listing_id=o.listing_id, status="submitted").exclude(pk=o.pk):
        other.status, other.status_reason = Offer.Status.REFUSED, _("Another offer was accepted.")
        other.save(update_fields=["status", "status_reason"])
    Mandate.objects.filter(pk=o.listing.mandate_id).update(status=Mandate.Status.UNDER_OFFER)
    deal = Deal(entity_id=o.entity_id, offer=o, price=o.amount, created_by=actor,
                commission=commission_of(o.listing.mandate, o.amount))
    assign_number(deal, module=M, setting="numbering.deal_pattern", name="deal")
    deal.save()


def effect_close_deal(deal: Deal, actor, data) -> None:
    """RG05 closing bills the commission to its payer; RG06 agent shares; the mandate is completed."""
    mandate = deal.offer.listing.mandate
    payer = mandate.owner if mandate.commission_payer == "owner" else deal.offer.buyer
    deal.deed_date = deal.deed_date or timezone.localdate()
    deal.invoice = bill(entity_id=deal.entity_id, customer=payer, actor=actor, origin=f"{M}.deal:{deal.pk}",
                        lines=[{"label": _("Agency commission %(n)s") % {"n": deal.number}, "quantity": 1,
                                "unit_price": deal.commission,
                                "tax_rate": _p("commission.tax_rate", deal.entity_id)}])
    if mandate.agent_id:
        rate = Decimal(str(_p("commission.agent_share", deal.entity_id)))
        AgentCommission.objects.create(entity_id=deal.entity_id, deal=deal, agent_id=mandate.agent_id, rate=rate,
                                       amount=(deal.commission * rate / 100).quantize(CENT, ROUND_HALF_UP))
    Mandate.objects.filter(pk=mandate.pk).update(status=Mandate.Status.COMPLETED)


def effect_cancel_deal(deal: Deal, actor, data) -> None:
    Mandate.objects.filter(pk=deal.offer.listing.mandate_id).update(status=Mandate.Status.ACTIVE)


def matching_listings(lead: Lead, actor=None, data=None) -> dict:
    """RG07 published listings of open mandates matching a lead (kind, type, city, budget, rooms)."""
    qs = Listing.objects.filter(entity_id=lead.entity_id, published=True, mandate__kind=lead.kind,
                                mandate__status="active", rooms__gte=lead.rooms_min)
    if lead.property_type:
        qs = qs.filter(property_type=lead.property_type)
    if lead.city:
        qs = qs.filter(city__iexact=lead.city)
    if lead.budget_max:
        qs = qs.filter(price__lte=lead.budget_max)
    return {"listings": [{"id": x.pk, "title": x.title, "price": str(x.price), "city": x.city} for x in qs]}


@transaction.atomic
def expire_mandates(*, entity_id: int, actor=None) -> int:
    """RG08 scheduled: active mandates past their end date expire."""
    n = 0
    for m in Mandate.objects.filter(entity_id=entity_id, status="active", end_date__lt=timezone.localdate()):
        m.status = Mandate.Status.EXPIRED
        m.save(update_fields=["status"])
        audit.log(actor=actor, action="expire", obj=m)
        emit("real_estate_agency.mandate.expired", payload(m, actor))
        n += 1
    return n


def pipeline(*, entity_id: int) -> dict:
    """R01 commercial pipeline: mandates by status, visits, offers, signed commission."""
    from django.db.models import Count, Sum
    return {"mandates": dict(Mandate.objects.filter(entity_id=entity_id).values_list("status").annotate(Count("id"))),
            "visits_done": Listing.objects.filter(entity_id=entity_id, visits__status="done").count(),
            "commission_closed": Deal.objects.filter(entity_id=entity_id, status="closed").aggregate(
                s=Sum("commission"))["s"] or Decimal("0")}


def publish(listing: Listing, actor, data) -> Listing:
    ensure_perm(actor, f"{M}.change_listing", entity_id=listing.entity_id)
    require(listing.mandate.status == "active", "RG02", _("Only listings of an active mandate are published."))
    listing.published = bool(data.get("published", True))
    listing.save(update_fields=["published"])
    return listing
