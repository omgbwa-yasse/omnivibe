"""Serializers: shape only. Business rules live in services."""
from __future__ import annotations

from rest_framework import serializers

from ..models import (
    Equipment,
    EquipmentType,
    LaborEntry,
    Location,
    MaintenancePlan,
    MaintenanceRequest,
    Meter,
    PartUsage,
    Site,
    SparePart,
    TaskList,
    WorkOrder,
    WorkOrderOperation,
)
from ..selectors import request_allowed_actions, wo_allowed_actions, wo_costs


def _name(user) -> str | None:
    return (user.get_full_name() or user.get_username()) if user else None


class ReferenceSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    code = serializers.CharField()
    label = serializers.SerializerMethodField()
    is_active = serializers.BooleanField()

    def get_label(self, obj) -> str:
        return obj.label()


class EquipmentTypeSerializer(ReferenceSerializer):
    prefix = serializers.CharField()
    default_criticality = serializers.CharField()
    meter_unit = serializers.CharField()
    spec_fields = serializers.JSONField()


class EquipmentTypeWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = EquipmentType
        fields = ["code", "labels", "order", "is_active", "prefix", "default_criticality", "meter_unit", "spec_fields"]


class SiteSerializer(serializers.ModelSerializer):
    unit_id = serializers.IntegerField()
    unit_name = serializers.CharField(source="unit.name", read_only=True)
    entity_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = Site
        fields = ["id", "entity_id", "code", "name", "unit_id", "unit_name", "address", "is_active"]


class LocationSerializer(serializers.ModelSerializer):
    site_id = serializers.UUIDField()
    parent_id = serializers.UUIDField(required=False, allow_null=True)

    class Meta:
        model = Location
        fields = ["id", "site_id", "parent_id", "code", "name", "kind"]


class MeterSerializer(serializers.ModelSerializer):
    class Meta:
        model = Meter
        fields = ["id", "name", "unit", "current_value", "last_read_at"]


class EquipmentSerializer(serializers.ModelSerializer):
    entity_id = serializers.IntegerField(read_only=True)
    type_id = serializers.IntegerField(read_only=True)
    type_label = serializers.SerializerMethodField()
    site_id = serializers.UUIDField(read_only=True)
    site_name = serializers.CharField(source="site.name", read_only=True)
    location_id = serializers.UUIDField(read_only=True, allow_null=True)
    location_name = serializers.CharField(source="location.name", read_only=True, default=None)
    parent_id = serializers.UUIDField(read_only=True, allow_null=True)

    class Meta:
        model = Equipment
        fields = ["id", "entity_id", "code", "name", "type_id", "type_label", "site_id", "site_name", "location_id",
                  "location_name", "parent_id", "criticality", "status", "status_reason", "manufacturer", "model_ref",
                  "serial_number", "commissioned_on", "warranty_until", "replacement_value", "specs", "scrapped_on",
                  "qr_token", "created_at", "updated_at"]
        read_only_fields = fields

    def get_type_label(self, eq) -> str:
        return eq.type.label()


class EquipmentDetailSerializer(EquipmentSerializer):
    meters = MeterSerializer(many=True, read_only=True)
    open_work_orders = serializers.SerializerMethodField()

    class Meta(EquipmentSerializer.Meta):
        fields = [*EquipmentSerializer.Meta.fields, "meters", "open_work_orders"]
        read_only_fields = fields

    def get_open_work_orders(self, eq) -> int:
        return eq.work_orders.filter(status__in=WorkOrder.OPEN).count()


class EquipmentWriteSerializer(serializers.Serializer):
    entity_id = serializers.IntegerField(required=False)
    name = serializers.CharField(max_length=200, required=False)
    type_id = serializers.IntegerField(required=False)
    site_id = serializers.UUIDField(required=False)
    location_id = serializers.UUIDField(required=False, allow_null=True)
    parent_id = serializers.UUIDField(required=False, allow_null=True)
    criticality = serializers.ChoiceField(choices=["A", "B", "C", ""], required=False)
    manufacturer = serializers.CharField(required=False, allow_blank=True)
    model_ref = serializers.CharField(required=False, allow_blank=True)
    serial_number = serializers.CharField(required=False, allow_blank=True)
    commissioned_on = serializers.DateField(required=False, allow_null=True)
    warranty_until = serializers.DateField(required=False, allow_null=True)
    replacement_value = serializers.DecimalField(max_digits=14, decimal_places=2, required=False, allow_null=True)
    specs = serializers.JSONField(required=False)


class SparePartSerializer(serializers.ModelSerializer):
    entity_id = serializers.IntegerField()

    class Meta:
        model = SparePart
        fields = ["id", "entity_id", "code", "name", "unit", "unit_cost", "is_active"]


class OperationSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkOrderOperation
        fields = ["id", "order", "label", "mandatory", "expects_measure", "done", "measure", "result_note", "done_at",
                  "task_id"]
        read_only_fields = fields


class LaborSerializer(serializers.ModelSerializer):
    technician_name = serializers.SerializerMethodField()
    cost = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)

    class Meta:
        model = LaborEntry
        fields = ["id", "technician_id", "technician_name", "work_date", "minutes", "hourly_rate", "cost"]
        read_only_fields = fields

    def get_technician_name(self, e) -> str | None:
        return _name(e.technician)


class PartUsageSerializer(serializers.ModelSerializer):
    part_code = serializers.CharField(source="part.code", read_only=True)
    part_name = serializers.CharField(source="part.name", read_only=True)
    cost = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)

    class Meta:
        model = PartUsage
        fields = ["id", "part_id", "part_code", "part_name", "quantity", "unit_cost", "cost"]
        read_only_fields = fields


class WorkOrderSerializer(serializers.ModelSerializer):
    entity_id = serializers.IntegerField(read_only=True)
    equipment_id = serializers.UUIDField(read_only=True, allow_null=True)
    equipment_label = serializers.SerializerMethodField()
    technician_id = serializers.IntegerField(read_only=True, allow_null=True)
    technician_name = serializers.SerializerMethodField()
    plan_id = serializers.UUIDField(read_only=True, allow_null=True)
    unit_id = serializers.IntegerField(read_only=True, allow_null=True)
    overdue = serializers.BooleanField(read_only=True)
    allowed_actions = serializers.SerializerMethodField()

    class Meta:
        model = WorkOrder
        fields = ["id", "entity_id", "number", "kind", "title", "status", "priority", "due_on", "planned_start",
                  "equipment_id", "equipment_label", "technician_id", "technician_name", "plan_id", "unit_id",
                  "stops_equipment", "overdue", "created_at", "allowed_actions"]
        read_only_fields = fields

    def get_equipment_label(self, wo) -> str | None:
        return str(wo.equipment) if wo.equipment_id else None

    def get_technician_name(self, wo) -> str | None:
        return _name(wo.technician)

    def get_allowed_actions(self, wo) -> list[str]:
        return wo_allowed_actions(self.context["request"].user, wo)


class WorkOrderDetailSerializer(WorkOrderSerializer):
    operations = OperationSerializer(many=True, read_only=True)
    labor = LaborSerializer(many=True, read_only=True)
    part_usages = PartUsageSerializer(many=True, read_only=True)
    costs = serializers.SerializerMethodField()
    request_id = serializers.SerializerMethodField()

    class Meta(WorkOrderSerializer.Meta):
        fields = [*WorkOrderSerializer.Meta.fields, "description", "started_at", "finished_at", "downtime_minutes",
                  "report", "failure_mode_id", "failure_cause_id", "remedy_id", "external_cost", "contractor",
                  "inspection_result", "certificate_ref", "hold_reason", "cancel_reason", "reopen_reason",
                  "validated_at", "operations", "labor", "part_usages", "costs", "request_id"]
        read_only_fields = fields

    def get_costs(self, wo) -> dict:
        return {k: str(v) for k, v in wo_costs(wo).items()}

    def get_request_id(self, wo) -> str | None:
        pk = MaintenanceRequest.objects.filter(work_order_id=wo.pk).values_list("pk", flat=True).first()
        return str(pk) if pk else None


class WorkOrderCreateSerializer(serializers.Serializer):
    entity_id = serializers.IntegerField()
    title = serializers.CharField(max_length=200, allow_blank=True)
    kind = serializers.ChoiceField(choices=WorkOrder.Kind.choices, default=WorkOrder.Kind.CORRECTIVE)
    equipment_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    priority = serializers.ChoiceField(choices=WorkOrder.Priority.choices, default=WorkOrder.Priority.NORMAL)
    due_on = serializers.DateField(required=False, allow_null=True, default=None)
    task_list_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    stops_equipment = serializers.BooleanField(default=False)
    unit_id = serializers.IntegerField(required=False, allow_null=True, default=None)


class WorkOrderUpdateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200, required=False)
    description = serializers.CharField(required=False, allow_blank=True)
    priority = serializers.ChoiceField(choices=WorkOrder.Priority.choices, required=False)
    due_on = serializers.DateField(required=False, allow_null=True)
    planned_start = serializers.DateTimeField(required=False, allow_null=True)
    stops_equipment = serializers.BooleanField(required=False)
    contractor = serializers.CharField(required=False, allow_blank=True)
    external_cost = serializers.DecimalField(max_digits=14, decimal_places=2, required=False)
    unit_id = serializers.IntegerField(required=False, allow_null=True)


class PlanActionSerializer(serializers.Serializer):
    technician_id = serializers.IntegerField()
    planned_start = serializers.DateTimeField()
    due_on = serializers.DateField(required=False, allow_null=True, default=None)


class ReasonSerializer(serializers.Serializer):
    reason = serializers.CharField(allow_blank=True)


class CompleteSerializer(serializers.Serializer):
    report = serializers.CharField(allow_blank=True)
    failure_mode_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    failure_cause_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    remedy_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    downtime_minutes = serializers.IntegerField(required=False, allow_null=True, default=None)
    inspection_result = serializers.CharField(required=False, allow_blank=True, default="")
    certificate_ref = serializers.CharField(required=False, allow_blank=True, default="")


class OperationRecordSerializer(serializers.Serializer):
    done = serializers.BooleanField()
    measure = serializers.CharField(required=False, allow_blank=True, default="")
    result_note = serializers.CharField(required=False, allow_blank=True, default="")


class OperationAddSerializer(serializers.Serializer):
    label = serializers.CharField(max_length=300)
    mandatory = serializers.BooleanField(default=False)


class LaborAddSerializer(serializers.Serializer):
    minutes = serializers.IntegerField()
    technician_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    work_date = serializers.DateField(required=False, allow_null=True, default=None)
    hourly_rate = serializers.DecimalField(max_digits=14, decimal_places=2, required=False, allow_null=True,
                                           default=None)


class PartAddSerializer(serializers.Serializer):
    part_id = serializers.UUIDField()
    quantity = serializers.DecimalField(max_digits=10, decimal_places=2)


class RequestSerializer(serializers.ModelSerializer):
    entity_id = serializers.IntegerField(read_only=True)
    equipment_id = serializers.UUIDField(read_only=True, allow_null=True)
    equipment_label = serializers.SerializerMethodField()
    work_order_id = serializers.UUIDField(read_only=True, allow_null=True)
    work_order_number = serializers.CharField(source="work_order.number", read_only=True, default=None)
    requester_name = serializers.SerializerMethodField()
    allowed_actions = serializers.SerializerMethodField()

    class Meta:
        model = MaintenanceRequest
        fields = ["id", "entity_id", "number", "equipment_id", "equipment_label", "description", "urgency",
                  "detection", "status", "reject_reason", "work_order_id", "work_order_number", "requester_name",
                  "created_at", "allowed_actions"]
        read_only_fields = fields

    def get_equipment_label(self, r) -> str | None:
        return str(r.equipment) if r.equipment_id else None

    def get_requester_name(self, r) -> str | None:
        return _name(r.created_by)

    def get_allowed_actions(self, r) -> list[str]:
        return request_allowed_actions(self.context["request"].user, r)


class RequestCreateSerializer(serializers.Serializer):
    entity_id = serializers.IntegerField()
    description = serializers.CharField(allow_blank=True)
    equipment_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    urgency = serializers.ChoiceField(choices=MaintenanceRequest.Urgency.choices, default="normal")
    detection = serializers.ChoiceField(choices=MaintenanceRequest.Detection.choices, default="operation")


class AcceptSerializer(serializers.Serializer):
    title = serializers.CharField(required=False, allow_blank=True, default="")
    technician_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    planned_start = serializers.DateTimeField(required=False, allow_null=True, default=None)
    due_on = serializers.DateField(required=False, allow_null=True, default=None)


class PlanSerializer(serializers.ModelSerializer):
    entity_id = serializers.IntegerField(read_only=True)
    equipment_id = serializers.UUIDField(read_only=True)
    equipment_label = serializers.CharField(source="equipment.__str__", read_only=True)
    meter_id = serializers.UUIDField(read_only=True, allow_null=True)
    task_list_id = serializers.UUIDField(read_only=True, allow_null=True)
    next_due_value = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True, allow_null=True)

    class Meta:
        model = MaintenancePlan
        fields = ["id", "entity_id", "name", "kind", "equipment_id", "equipment_label", "trigger", "interval_days",
                  "meter_id", "interval_value", "task_list_id", "lead_days", "stops_equipment", "inspection_body",
                  "last_done_on", "last_done_value", "next_due_on", "next_due_value", "is_active"]
        read_only_fields = fields


class PlanWriteSerializer(serializers.Serializer):
    entity_id = serializers.IntegerField(required=False)
    name = serializers.CharField(max_length=200)
    equipment_id = serializers.UUIDField()
    kind = serializers.ChoiceField(choices=MaintenancePlan.Kind.choices, default="preventive")
    trigger = serializers.ChoiceField(choices=MaintenancePlan.Trigger.choices, default="calendar")
    interval_days = serializers.IntegerField(required=False, allow_null=True, default=None)
    meter_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    interval_value = serializers.DecimalField(max_digits=14, decimal_places=2, required=False, allow_null=True,
                                              default=None)
    task_list_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    lead_days = serializers.IntegerField(required=False, allow_null=True, default=None)
    stops_equipment = serializers.BooleanField(default=False)
    inspection_body = serializers.CharField(required=False, allow_blank=True, default="")
    last_done_on = serializers.DateField(required=False, allow_null=True, default=None)


class TaskListSerializer(serializers.ModelSerializer):
    entity_id = serializers.IntegerField()
    steps = serializers.SerializerMethodField()

    class Meta:
        model = TaskList
        fields = ["id", "entity_id", "name", "estimated_minutes", "is_active", "steps"]

    def get_steps(self, tl) -> list[dict]:
        return [{"order": s.order, "label": s.label, "mandatory": s.mandatory, "expects_measure": s.expects_measure}
                for s in tl.steps.all()]
