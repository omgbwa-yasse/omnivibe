from omni.vertical import VResource

from . import services as s
from .models import (
    Bom,
    BomLine,
    ControlPoint,
    Downtime,
    DowntimeReason,
    ManufacturingOrder,
    OrderComponent,
    QualityCheck,
    RoutingStep,
    ScrapReason,
    ScrapRecord,
    Workcenter,
    WorkOrder,
)
from .workflows import bom_flow, order_flow

M = "manufacturing"
R = []
REF = ["id", "entity_id", "code", "name", "order", "is_active"]


def res(**kw):
    kw.setdefault("filters", set())
    R.append(VResource(module=M, **kw))
    return R[-1]


res(
    model=Workcenter,
    endpoint=f"{M}/workcenters",
    label="Postes de travail",
    group="Référentiels",
    fields=REF + ["hourly_cost", "hours_per_day"],
    writable=["code", "name", "order", "is_active", "hourly_cost", "hours_per_day"],
    filters={"code"},
    ordering="order",
    actions={"oee": s.workcenter_oee},
)
res(
    model=DowntimeReason,
    endpoint=f"{M}/downtime-reasons",
    label="Motifs d'arrêt",
    group="Référentiels",
    fields=REF + ["planned"],
    writable=["code", "name", "order", "is_active", "planned"],
    ordering="order",
)
res(
    model=ScrapReason,
    endpoint=f"{M}/scrap-reasons",
    label="Motifs de rebut",
    group="Référentiels",
    fields=REF,
    writable=["code", "name", "order", "is_active"],
    ordering="order",
)
res(
    model=ControlPoint,
    endpoint=f"{M}/control-points",
    label="Points de contrôle (HACCP)",
    group="Référentiels",
    fields=REF + ["critical", "limits", "blocking"],
    writable=["code", "name", "order", "is_active", "critical", "limits", "blocking"],
    ordering="order",
)
res(
    model=Bom,
    endpoint=f"{M}/boms",
    label="Nomenclatures",
    group="Ingénierie",
    workflow=bom_flow,
    fields=["id", "entity_id", "code", "product_id", "version", "quantity", "notes", "status"],
    writable=["code", "product_id", "version", "quantity", "notes"],
    filters={"code", "product_id", "status"},
    ordering="code",
    actions={"cost": s.bom_cost},
)
res(
    model=BomLine,
    endpoint=f"{M}/bom-lines",
    label="Composants",
    group="Ingénierie",
    validate=s.validate_bom_line,
    fields=["id", "entity_id", "bom_id", "component_id", "quantity", "scrap_rate", "sub_bom_id"],
    writable=["bom_id", "component_id", "quantity", "scrap_rate", "sub_bom_id"],
    filters={"bom_id"},
)
res(
    model=RoutingStep,
    endpoint=f"{M}/routing",
    label="Gamme opératoire",
    group="Ingénierie",
    fields=["id", "entity_id", "bom_id", "sequence", "name", "workcenter_id", "minutes", "setup_minutes"],
    writable=["bom_id", "sequence", "name", "workcenter_id", "minutes", "setup_minutes"],
    filters={"bom_id"},
    ordering="sequence",
)
res(
    model=ManufacturingOrder,
    endpoint=f"{M}/orders",
    label="Ordres de fabrication",
    group="Production",
    workflow=order_flow,
    validate=s.validate_order,
    numbering={"setting": "numbering.order_pattern", "name": "order"},
    fields=[
        "id",
        "entity_id",
        "number",
        "bom_id",
        "quantity",
        "planned_start",
        "planned_end",
        "origin",
        "produced_quantity",
        "scrap_quantity",
        "planned_cost",
        "material_cost",
        "labour_cost",
        "unit_cost",
        "lot_id",
        "done_on",
        "status",
        "status_reason",
    ],
    writable=["bom_id", "quantity", "planned_start", "planned_end", "origin"],
    filters={"status", "bom_id", "number"},
    calendar="planned_start",
    actions={"variance": s.variance, "trace": s.trace},
)
res(
    model=OrderComponent,
    endpoint=f"{M}/order-components",
    label="Composants à consommer",
    group="Production",
    fields=[
        "id",
        "entity_id",
        "order_id",
        "component_id",
        "planned_quantity",
        "consumed_quantity",
        "lot_id",
        "unit_cost",
    ],
    writable=["consumed_quantity", "lot_id"],
    filters={"order_id"},
)
res(
    model=WorkOrder,
    endpoint=f"{M}/work-orders",
    label="Opérations",
    group="Production",
    fields=[
        "id",
        "entity_id",
        "order_id",
        "sequence",
        "name",
        "workcenter_id",
        "planned_minutes",
        "actual_minutes",
        "good_quantity",
        "scrap_quantity",
        "operator",
        "started_at",
        "finished_at",
        "status",
    ],
    writable=["operator"],
    filters={"order_id", "workcenter_id", "status"},
    in_menu=True,
    actions={"start": s.start_work_order, "finish": s.finish_work_order},
    action_states={"start": ["pending"], "finish": ["running"]},
    action_perms=("record_workorder",),
)
res(
    model=ScrapRecord,
    endpoint=f"{M}/scraps",
    label="Rebuts",
    group="Suivi",
    validate=s.record_scrap,
    fields=["id", "entity_id", "order_id", "product_id", "quantity", "reason_id", "date"],
    writable=["order_id", "product_id", "quantity", "reason_id", "date"],
    filters={"order_id", "reason_id"},
    ordering="-date",
    in_menu=True,
)
res(
    model=Downtime,
    endpoint=f"{M}/downtimes",
    label="Arrêts",
    group="Suivi",
    fields=["id", "entity_id", "workcenter_id", "work_order_id", "reason_id", "date", "minutes", "notes"],
    writable=["workcenter_id", "work_order_id", "reason_id", "date", "minutes", "notes"],
    filters={"workcenter_id", "reason_id"},
    ordering="-date",
)
res(
    model=QualityCheck,
    endpoint=f"{M}/quality-checks",
    label="Contrôles qualité",
    group="Suivi",
    fields=["id", "entity_id", "order_id", "point_id", "measured", "result", "corrective_action", "date"],
    writable=["order_id", "point_id", "measured", "result", "corrective_action", "date"],
    filters={"order_id", "point_id", "result"},
    ordering="-date",
    in_menu=True,
)

urlpatterns = [u for r in R for u in r.urls()]

from omni.vertical import side_menu  # noqa: E402

from . import dashboard  # noqa: E402,F401

side_menu(M, "orders", "work-orders", "boms", create="orders", counts={"orders": "status=confirmed"})
