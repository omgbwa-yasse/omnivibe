from __future__ import annotations

from django.utils import timezone
from rest_framework import serializers

from ..models import CycleDay, Requirement, Roster, RotationCycle, Shift, ShiftType, SwapRequest, Team, WorkPost


class ShiftTypeSerializer(serializers.ModelSerializer):
    minutes = serializers.IntegerField(read_only=True)

    class Meta:
        model = ShiftType
        fields = ["id", "code", "name", "starts_at", "ends_at", "break_minutes", "color", "kind", "is_active",
                  "is_system", "minutes"]
        read_only_fields = ["is_system"]


class WorkPostSerializer(serializers.ModelSerializer):
    unit_id = serializers.IntegerField()
    unit_name = serializers.CharField(source="unit.name", read_only=True)

    class Meta:
        model = WorkPost
        fields = ["id", "code", "name", "unit_id", "unit_name", "qualification", "is_active", "is_system"]
        read_only_fields = ["is_system"]


class TeamSerializer(serializers.ModelSerializer):
    unit_id = serializers.IntegerField()
    unit_name = serializers.CharField(source="unit.name", read_only=True)
    members = serializers.SerializerMethodField()

    class Meta:
        model = Team
        fields = ["id", "code", "name", "unit_id", "unit_name", "is_active", "is_system", "members"]
        read_only_fields = ["is_system"]

    def get_members(self, t) -> list[dict]:
        return [{"employee_id": str(m.employee_id), "name": m.employee.full_name, "cycle_offset": m.cycle_offset}
                for m in t.members.select_related("employee")]


class CycleDaySerializer(serializers.ModelSerializer):
    shift_type_code = serializers.CharField(source="shift_type.code", default="", read_only=True)

    class Meta:
        model = CycleDay
        fields = ["index", "shift_type_id", "shift_type_code"]


class CycleSerializer(serializers.ModelSerializer):
    days = CycleDaySerializer(many=True, read_only=True)

    class Meta:
        model = RotationCycle
        fields = ["id", "code", "name", "starts_on", "is_active", "is_system", "days"]
        read_only_fields = ["is_system"]


class RequirementSerializer(serializers.ModelSerializer):
    post_id = serializers.UUIDField()
    shift_type_id = serializers.UUIDField()
    post_name = serializers.CharField(source="post.name", read_only=True)
    shift_type_code = serializers.CharField(source="shift_type.code", read_only=True)

    class Meta:
        model = Requirement
        fields = ["id", "post_id", "post_name", "shift_type_id", "shift_type_code", "weekday", "headcount"]


class RosterSerializer(serializers.ModelSerializer):
    unit_id = serializers.IntegerField(read_only=True)
    unit_name = serializers.CharField(source="unit.name", read_only=True)

    class Meta:
        model = Roster
        fields = ["id", "unit_id", "unit_name", "name", "starts_on", "ends_on", "status", "published_at",
                  "locked_at", "reopen_reason"]


class ShiftSerializer(serializers.ModelSerializer):
    employee_id = serializers.UUIDField(read_only=True)
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    shift_type_code = serializers.CharField(source="shift_type.code", default="", read_only=True)
    color = serializers.SerializerMethodField()
    post_name = serializers.CharField(source="post.name", default="", read_only=True)
    start = serializers.SerializerMethodField()
    end = serializers.SerializerMethodField()
    minutes = serializers.IntegerField(read_only=True)

    class Meta:
        model = Shift
        fields = ["id", "roster_id", "employee_id", "employee_name", "date", "shift_type_id", "shift_type_code",
                  "color", "post_id", "post_name", "start", "end", "starts_at", "ends_at", "break_minutes", "kind",
                  "status", "note", "minutes"]

    def get_color(self, s) -> str:
        return s.shift_type.color if s.shift_type else "#6b7280"

    def get_start(self, s) -> str:
        return f"{timezone.localtime(s.starts_at):%H:%M}"

    def get_end(self, s) -> str:
        return f"{timezone.localtime(s.ends_at):%H:%M}"


class ShiftInputSerializer(serializers.Serializer):
    employee_id = serializers.UUIDField(required=False)
    date = serializers.DateField(required=False)
    shift_type_id = serializers.UUIDField(required=False, allow_null=True)
    post_id = serializers.UUIDField(required=False, allow_null=True)
    starts_at = serializers.TimeField(required=False, allow_null=True)
    ends_at = serializers.TimeField(required=False, allow_null=True)
    break_minutes = serializers.IntegerField(required=False, allow_null=True, min_value=0, max_value=600)
    kind = serializers.ChoiceField(choices=ShiftType.Kind.choices, required=False)
    note = serializers.CharField(required=False, allow_blank=True, max_length=300)
    reason = serializers.CharField(required=False, allow_blank=True, max_length=300)


class SwapSerializer(serializers.ModelSerializer):
    requester_name = serializers.CharField(source="requester.full_name", read_only=True)
    colleague_name = serializers.CharField(source="colleague.full_name", read_only=True)
    date = serializers.DateField(source="shift.date", read_only=True)
    their_date = serializers.DateField(source="their_shift.date", default=None, read_only=True)
    allowed_actions = serializers.SerializerMethodField()

    class Meta:
        model = SwapRequest
        fields = ["id", "shift_id", "their_shift_id", "requester_id", "requester_name", "colleague_id",
                  "colleague_name", "date", "their_date", "status", "note", "decision_note", "created_at",
                  "allowed_actions"]

    def get_allowed_actions(self, r) -> list[str]:
        from .. import permissions as perms
        from ..services.common import can_unit, is_self
        user = self.context["request"].user
        out = []
        if r.status == "requested" and is_self(user, r.colleague):
            out.append("answer")
        if r.status == "accepted" and not is_self(user, r.requester) and not is_self(user, r.colleague) and \
                can_unit(user, perms.APPROVE, r.entity_id, r.shift.roster.unit_id):
            out.append("decide")
        if r.status in ("requested", "accepted") and is_self(user, r.requester):
            out.append("cancel")
        return out
