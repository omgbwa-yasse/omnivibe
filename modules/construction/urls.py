from omni.vertical import VResource

from . import services as s
from .models import (Estimate, EstimateLine, MaterialIssue, ProgressStatement, Site, SiteDiary, StatementLine,
                     Subcontract, WorkUnit)
from .workflows import estimate_flow, site_flow, statement_flow, subcontract_flow

M = "construction"
R = []


def res(**kw):
    R.append(VResource(module=M, **kw))
    return R[-1]


res(model=WorkUnit, endpoint=f"{M}/work-units", label="Unités d'ouvrage",
    fields=["id", "entity_id", "code", "name", "order", "is_active"], writable=["code", "name", "order", "is_active"],
    filters={"code"}, ordering="order")
res(model=Site, endpoint=f"{M}/sites", label="Chantiers", workflow=site_flow,
    fields=["id", "entity_id", "code", "name", "client_id", "project_id", "address", "planned_start", "planned_end",
            "contract_amount", "currency", "tax_rate", "retention_rate", "advance_amount", "received_on",
            "guarantee_end", "status", "status_reason"],
    writable=["code", "name", "client_id", "project_id", "address", "planned_start", "planned_end", "currency",
              "tax_rate", "retention_rate", "advance_amount"],
    filters={"code", "status", "client_id", "project_id"}, ordering="code",
    actions={"issue_material": s.issue_material, "order_materials": s.order_materials, "margin": s.site_margin},
    action_perms=("issue_material",))
res(model=Estimate, endpoint=f"{M}/estimates", label="Devis métrés (DQE)", workflow=estimate_flow,
    numbering={"setting": "numbering.estimate_pattern", "name": "estimate"},
    fields=["id", "entity_id", "number", "site_id", "title", "total", "status", "status_reason"],
    writable=["site_id", "title"], filters={"site_id", "status", "number"})
res(model=EstimateLine, endpoint=f"{M}/estimate-lines", label="Lignes de devis", validate=s.validate_line,
    fields=["id", "entity_id", "estimate_id", "lot", "code", "description", "unit_id", "quantity", "unit_price",
            "amount"],
    writable=["estimate_id", "lot", "code", "description", "unit_id", "quantity", "unit_price"],
    filters={"estimate_id", "lot"}, ordering="code")
res(model=ProgressStatement, endpoint=f"{M}/statements", label="Situations de travaux", workflow=statement_flow,
    validate=s.validate_statement,
    fields=["id", "entity_id", "number", "site_id", "period_end", "cumulative", "previous", "period_amount",
            "retention", "advance_recovery", "net_untaxed", "invoice_id", "status"],
    writable=["site_id", "period_end"], filters={"site_id", "status", "period_end"}, ordering="period_end",
    actions={"progress": s.set_progress})
res(model=StatementLine, endpoint=f"{M}/statement-lines", label="Avancement par poste",
    fields=["id", "entity_id", "statement_id", "item_id", "cumulative_quantity", "cumulative_amount"],
    writable=[], filters={"statement_id", "item_id"})
res(model=Subcontract, endpoint=f"{M}/subcontracts", label="Sous-traitance", workflow=subcontract_flow,
    fields=["id", "entity_id", "site_id", "subcontractor_id", "scope", "amount", "retention_rate",
            "approved_by_client", "paid", "status", "status_reason"],
    writable=["site_id", "subcontractor_id", "scope", "amount", "retention_rate", "approved_by_client"],
    filters={"site_id", "status", "subcontractor_id"}, actions={"pay": s.pay_subcontractor},
    action_perms=("pay_subcontract",))
res(model=SiteDiary, endpoint=f"{M}/diary", label="Journal de chantier",
    fields=["id", "entity_id", "site_id", "date", "weather", "workforce", "works_done", "incidents", "visitors"],
    writable=["site_id", "date", "weather", "workforce", "works_done", "incidents", "visitors"],
    filters={"site_id", "date"}, ordering="-date")
res(model=MaterialIssue, endpoint=f"{M}/material-issues", label="Sorties de matériaux",
    fields=["id", "entity_id", "site_id", "product_id", "quantity", "date", "stock_move_id"], writable=[],
    filters={"site_id", "product_id", "date"}, ordering="-date")

urlpatterns = [u for r in R for u in r.urls()]

from . import dashboard  # noqa: E402,F401  (registers the indicators of /apps/construction)

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("construction", "sites", "statements", "diary")
