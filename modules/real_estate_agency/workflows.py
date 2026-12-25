from omni.vertical import T, Workflow, declare

from . import services as s
from .models import Deal, Lead, Mandate, Offer, Visit

M = "real_estate_agency"
declare(M, ["real_estate_agency.mandate.expired"])

mandate_flow = Workflow(Mandate, M, {
    "activate": T(("draft",), "active", "activate_mandate", "real_estate_agency.mandate.activated", "activated_at"),
    "cancel": T(("draft", "active"), "cancelled", "activate_mandate", "real_estate_agency.mandate.cancelled",
                reason=True),
}, guards={"activate": s.guard_activate})
visit_flow = Workflow(Visit, M, {
    "done": T(("planned",), "done", "change_visit", "real_estate_agency.visit.done"),
    "no_show": T(("planned",), "no_show", "change_visit"),
    "cancel": T(("planned",), "cancelled", "change_visit", reason=True),
})
offer_flow = Workflow(Offer, M, {
    "accept": T(("submitted",), "accepted", "decide_offer", "real_estate_agency.offer.accepted"),
    "refuse": T(("submitted",), "refused", "decide_offer", reason=True),
    "withdraw": T(("submitted",), "withdrawn", "change_offer", reason=True),
}, effects={"accept": s.accept_offer})
deal_flow = Workflow(Deal, M, {
    "close": T(("signed",), "closed", "close_deal", "real_estate_agency.deal.closed"),
    "cancel": T(("signed",), "cancelled", "close_deal", "real_estate_agency.deal.cancelled", reason=True),
}, effects={"close": s.effect_close_deal, "cancel": s.effect_cancel_deal})
lead_flow = Workflow(Lead, M, {
    "win": T(("open",), "won", "change_lead"),
    "lose": T(("open",), "lost", "change_lead", reason=True),
})
