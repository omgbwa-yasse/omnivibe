"""Serializers of module 33: shape only, no business rule."""
from __future__ import annotations

from rest_framework import serializers

from .. import models as m


class PunchSerializer(serializers.ModelSerializer):
    class Meta:
        model = m.Punch
        fields = ["id", "at", "day", "direction", "source", "note", "cancelled_at", "cancel_reason"]


class PunchInputSerializer(serializers.Serializer):
    at = serializers.DateTimeField(required=False, allow_null=True)
    direction = serializers.ChoiceField(choices=["", "in", "out"], required=False, default="")
    note = serializers.CharField(required=False, allow_blank=True, default="")


class DaySerializer(serializers.ModelSerializer):
    absence_type_code = serializers.CharField(source="absence_type.code", default=None, read_only=True)

    class Meta:
        model = m.AttendanceDay
        fields = ["date", "status", "planned_minutes", "worked_minutes", "absence_minutes", "late_minutes",
                  "early_minutes", "overtime_minutes", "night_minutes", "absence_type_code", "is_holiday",
                  "late_accepted"]


class AnomalySerializer(serializers.ModelSerializer):
    employee_id = serializers.UUIDField(read_only=True)
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)

    class Meta:
        model = m.Anomaly
        fields = ["id", "employee_id", "employee_name", "date", "kind", "status", "minutes", "resolution",
                  "resolved_at"]


class SettleSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=["add_punch", "accept", "dismiss"])
    reason = serializers.CharField()
    at = serializers.DateTimeField(required=False, allow_null=True)
    direction = serializers.ChoiceField(choices=["", "in", "out"], required=False, default="")


class LeaveRequestSerializer(serializers.ModelSerializer):
    employee_id = serializers.UUIDField(read_only=True)
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    absence_type_id = serializers.UUIDField(read_only=True)
    absence_type_code = serializers.CharField(source="absence_type.code", read_only=True)
    absence_type_name = serializers.CharField(source="absence_type.name", read_only=True)
    color = serializers.CharField(source="absence_type.color", read_only=True)
    has_attachment = serializers.SerializerMethodField()
    allowed_actions = serializers.SerializerMethodField()

    class Meta:
        model = m.LeaveRequest
        fields = ["id", "number", "employee_id", "employee_name", "absence_type_id", "absence_type_code",
                  "absence_type_name", "color", "starts_on", "start_afternoon", "ends_on", "end_morning", "hours",
                  "days", "reason", "status", "submitted_at", "manager_at", "hr_at", "decision_note",
                  "has_attachment", "attachment_name", "allowed_actions", "created_at"]

    def get_has_attachment(self, r) -> bool:
        return bool(r.attachment)

    def get_allowed_actions(self, r) -> list[str]:
        from ..selectors import request_actions
        request = self.context.get("request")
        return request_actions(request.user, r) if request else []

    def to_representation(self, instance):
        from ..services.leave import can_read_reason
        data = super().to_representation(instance)
        request = self.context.get("request")
        if request and not can_read_reason(request.user, instance):
            data.update(reason="", attachment_name="", has_attachment=False, absence_type_code="",
                        absence_type_name="Absence", color="#6b7280")
        return data


class LeaveInputSerializer(serializers.Serializer):
    employee_id = serializers.UUIDField(required=False)
    absence_type_id = serializers.UUIDField()
    starts_on = serializers.DateField()
    ends_on = serializers.DateField()
    start_afternoon = serializers.BooleanField(required=False, default=False)
    end_morning = serializers.BooleanField(required=False, default=False)
    hours = serializers.DecimalField(max_digits=6, decimal_places=2, required=False, allow_null=True)
    reason = serializers.CharField(required=False, allow_blank=True, default="")
    submit = serializers.BooleanField(required=False, default=True)


class OvertimeSerializer(serializers.ModelSerializer):
    employee_id = serializers.UUIDField(read_only=True)
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    rule_code = serializers.CharField(source="rule.code", read_only=True)
    rule_name = serializers.CharField(source="rule.name", read_only=True)

    class Meta:
        model = m.OvertimeEntry
        fields = ["id", "employee_id", "employee_name", "date", "rule_code", "rule_name", "minutes", "status",
                  "decided_at", "note"]


class PeriodSerializer(serializers.ModelSerializer):
    class Meta:
        model = m.AttendancePeriod
        fields = ["id", "starts_on", "ends_on", "status", "closed_at", "reopen_reason"]


class TimesheetSerializer(serializers.ModelSerializer):
    employee_id = serializers.UUIDField(read_only=True)
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    employee_number = serializers.CharField(source="employee.number", read_only=True)

    class Meta:
        model = m.Timesheet
        fields = ["id", "employee_id", "employee_name", "employee_number", "status", "totals", "employee_at",
                  "validated_at", "forced_reason"]


class MovementSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="balance.employee.full_name", read_only=True)
    absence_type_code = serializers.CharField(source="balance.absence_type.code", read_only=True)

    class Meta:
        model = m.BalanceMovement
        fields = ["id", "employee_name", "absence_type_code", "kind", "days", "on", "reason", "approved",
                  "created_at"]


class SlotSerializer(serializers.ModelSerializer):
    class Meta:
        model = m.ScheduleSlot
        fields = ["week", "weekday", "starts_at", "ends_at", "break_minutes"]


class ScheduleSerializer(serializers.ModelSerializer):
    slots = SlotSerializer(many=True, required=False)
    weekly_minutes = serializers.SerializerMethodField()

    class Meta:
        model = m.WorkSchedule
        fields = ["id", "code", "name", "kind", "cycle_weeks", "cycle_start", "flexible_weekly_minutes",
                  "late_tolerance", "is_default", "is_active", "is_system", "slots", "weekly_minutes"]
        read_only_fields = ["is_system"]

    def get_weekly_minutes(self, s) -> int:
        from ..services.schedule import weekly_minutes
        return weekly_minutes(s)


class HolidaySerializer(serializers.ModelSerializer):
    class Meta:
        model = m.Holiday
        fields = ["id", "date", "name", "paid", "half_day", "from_pack"]
        read_only_fields = ["from_pack"]


def reference_serializer(model_cls):
    class Meta:
        model = model_cls
        exclude = ["entity", "created_by", "updated_by"]
        read_only_fields = ["is_system"] if hasattr(model_cls, "is_system") else []

    return type(f"{model_cls.__name__}Serializer", (serializers.ModelSerializer,), {"Meta": Meta})


class SheetQuerySerializer(serializers.Serializer):
    date = serializers.DateField(required=False)
    unit = serializers.IntegerField(required=False)


class SheetRowSerializer(serializers.Serializer):
    employee_id = serializers.CharField(max_length=40)
    # `in` is a Python keyword: declared through get_fields
    out = serializers.CharField(max_length=8, allow_blank=True, default="")

    def get_fields(self):
        return {**super().get_fields(), "in": serializers.CharField(max_length=8, allow_blank=True, default="")}


class SheetInputSerializer(serializers.Serializer):
    date = serializers.DateField()
    note = serializers.CharField(max_length=255, allow_blank=True, default="")
    rows = SheetRowSerializer(many=True, max_length=500)
