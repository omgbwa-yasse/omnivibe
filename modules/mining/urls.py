from omni.vertical import VResource

from . import services as s
from .models import Blast, EnvReading, Explosive, MagazineEntry, Material, Production, Site, Ticket, Title
from .workflows import blast_flow

M = "mining"
REF = ["code", "name", "order", "is_active"]


def V(model, ep, label, fields, writable, filters=frozenset(), **kw):
    return VResource(model=model, endpoint=f"{M}/{ep}", module=M, label=label, fields=["id", "entity_id", *fields],
                     writable=writable, filters=set(filters), **kw)


TI = ["number", "kind", "holder_id", "area_ha", "valid_from", "valid_to", "annual_cap_t"]
MA = ["unit", "royalty_rate", "royalty_per_unit", "price"]
TK = ["site_id", "material_id", "customer_id", "truck", "axles", "gross_t", "tare_t"]
R = [
    V(Title, "titles", "Titres", TI, TI, {"kind"}),
    V(Site, "sites", "Sites", ["code", "name", "title_id"], ["code", "name", "title_id"], {"title_id"},
      actions={"dashboard": s.site_dashboard}),
    V(Material, "materials", "Produits", [*REF, *MA], [*REF, *MA], {"is_active"}),
    V(Explosive, "explosives", "Explosifs", [*REF, "unit"], [*REF, "unit"], {"is_active"}),
    V(MagazineEntry, "magazine", "Registre des explosifs",
      ["explosive_id", "at", "kind", "quantity", "blast_id", "reference", "blaster"],
      ["explosive_id", "at", "kind", "quantity", "blast_id", "reference", "blaster"], {"explosive_id", "kind", "blast_id"},
      validate=s.validate_magazine),
    V(Blast, "blasts", "Tirs", ["site_id", "planned_at", "holes", "expected_t", "blaster", "misfires", "status"],
      ["site_id", "planned_at", "holes", "expected_t", "blaster"], {"site_id", "status"}, workflow=blast_flow,
      actions={"balance": s.blast_balance}),
    V(Production, "production", "Production", ["site_id", "date", "material_id", "quantity", "grade", "shift"],
      ["site_id", "date", "material_id", "quantity", "grade", "shift"], {"site_id", "material_id"},
      validate=s.validate_production),
    V(Ticket, "tickets", "Pesées", ["number", *TK, "net_t", "unit_price", "amount", "royalty", "invoice_number", "at"],
      TK, {"site_id", "customer_id", "material_id"}, validate=s.validate_ticket,
      actions={"invoice": s.invoice_ticket}),
    V(EnvReading, "environment", "Suivi environnemental", ["site_id", "at", "parameter", "value", "exceeds"],
      ["site_id", "at", "parameter", "value"], {"site_id", "parameter"}, validate=s.validate_reading),
]
urlpatterns = [u for r in R for u in r.urls()]

from . import dashboard  # noqa: E402,F401  (registers the indicators of /apps/mining)

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("mining", "production", "blasts", "tickets")
