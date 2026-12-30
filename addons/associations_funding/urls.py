from omni.vertical import VResource, side_menu
from .models import FundingCampaign, Donation

M = "associations_funding"
R = [
    VResource(model=FundingCampaign, endpoint=f"{M}/campaigns", module=M, label="Campagnes de dons",
              group="Financements", fields=["id","entity_id","association_id","title","goal","collected","currency","starts_on","ends_on","status"],
              writable=["association_id","title","goal","currency","starts_on","ends_on"],
              filters={"association_id","status"}, ordering="-starts_on"),
    VResource(model=Donation, endpoint=f"{M}/donations", module=M, label="Dons",
              group="Financements", fields=["id","entity_id","campaign_id","donor_name","donor_contact_id","amount","currency","donated_on","method","status","receipt_number"],
              writable=["campaign_id","donor_name","donor_contact_id","amount","currency","donated_on","method","receipt_number"],
              filters={"campaign_id","status","method"}, association_filter="campaign__association_id",
              ordering="-donated_on"),
]
side_menu(M, "campaigns", "donations")
urlpatterns = [u for r in R for u in r.urls()]
