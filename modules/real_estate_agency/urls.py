from omni.vertical import VResource

from . import services as s
from .models import AgentCommission, Deal, Lead, Listing, Mandate, Offer, Visit
from .workflows import deal_flow, lead_flow, mandate_flow, offer_flow, visit_flow

M = "real_estate_agency"
mandates = VResource(
    model=Mandate, endpoint=f"{M}/mandates", module=M, label="Mandats", workflow=mandate_flow,
    validate=s.validate_mandate, numbering={"setting": "numbering.mandate_pattern", "name": "mandate"},
    fields=["id", "entity_id", "number", "owner_id", "kind", "exclusive", "start_date", "end_date", "asking_price",
            "currency", "commission_rate", "commission_fixed", "commission_payer", "contract_id", "agent_id",
            "status", "status_reason"],
    writable=["owner_id", "kind", "exclusive", "start_date", "end_date", "asking_price", "currency",
              "commission_rate", "commission_fixed", "commission_payer", "contract_id", "agent_id"],
    filters={"status", "kind", "owner_id", "agent_id", "end_date"}, ordering="-start_date")
listings = VResource(
    model=Listing, endpoint=f"{M}/listings", module=M, label="Biens proposés",
    fields=["id", "entity_id", "mandate_id", "title", "property_type", "address", "city", "district", "surface",
            "land_surface", "rooms", "price", "title_deed", "description", "published"],
    writable=["mandate_id", "title", "property_type", "address", "city", "district", "surface", "land_surface",
              "rooms", "price", "title_deed", "description"],
    filters={"city", "property_type", "published", "price", "rooms", "mandate_id"}, ordering="-id",
    actions={"publish": s.publish})
leads = VResource(
    model=Lead, endpoint=f"{M}/leads", module=M, label="Prospects", workflow=lead_flow,
    fields=["id", "entity_id", "contact_id", "kind", "property_type", "city", "budget_max", "rooms_min", "notes",
            "status"],
    writable=["contact_id", "kind", "property_type", "city", "budget_max", "rooms_min", "notes"],
    filters={"status", "kind", "city", "contact_id"}, actions={"matches": s.matching_listings})
visits = VResource(
    model=Visit, endpoint=f"{M}/visits", module=M, label="Visites", workflow=visit_flow, validate=s.validate_visit,
    fields=["id", "entity_id", "listing_id", "visitor_id", "agent_id", "scheduled_at", "interest", "feedback",
            "status"],
    writable=["listing_id", "visitor_id", "agent_id", "scheduled_at", "interest", "feedback"],
    filters={"status", "listing_id", "agent_id", "scheduled_at"}, ordering="scheduled_at")
offers = VResource(
    model=Offer, endpoint=f"{M}/offers", module=M, label="Offres", workflow=offer_flow, validate=s.validate_offer,
    fields=["id", "entity_id", "listing_id", "buyer_id", "amount", "conditions", "valid_until", "status",
            "status_reason"],
    writable=["listing_id", "buyer_id", "amount", "conditions", "valid_until"],
    filters={"status", "listing_id", "buyer_id"})
deals = VResource(
    model=Deal, endpoint=f"{M}/deals", module=M, label="Ventes conclues", workflow=deal_flow,
    fields=["id", "entity_id", "number", "offer_id", "price", "commission", "notary_id", "deed_date", "invoice_id",
            "status", "status_reason"],
    writable=["notary_id", "deed_date"], filters={"status", "number"})
shares = VResource(
    model=AgentCommission, endpoint=f"{M}/agent-commissions", module=M, label="Commissions des agents",
    fields=["id", "entity_id", "deal_id", "agent_id", "rate", "amount", "paid"], writable=["paid"],
    filters={"agent_id", "paid", "deal_id"})

urlpatterns = [u for r in (mandates, listings, leads, visits, offers, deals, shares) for u in r.urls()]

from . import dashboard  # noqa: E402,F401  (registers the indicators of /apps/real_estate_agency)

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("real_estate_agency", "mandates", "visits", "leads", "offers")
