from omni.vertical import VResource, side_menu
from .models import LocalRuleSet

M = "associations_rules"
R = [VResource(model=LocalRuleSet, endpoint=f"{M}/rules", module=M, label="Règles locales",
               group="Configuration", fields=["id","entity_id","country","association_type_id","legal_reference","notice_days","max_proxies","membership_currency","active"],
               writable=["country","association_type_id","legal_reference","notice_days","max_proxies","membership_currency","active"],
               filters={"country","association_type_id","active"}, ordering="country")]
side_menu(M, "rules")
urlpatterns = [u for r in R for u in r.urls()]
