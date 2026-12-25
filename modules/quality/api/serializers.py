from __future__ import annotations

from rest_framework import serializers

from ..models import Action, ManagementReview, NonConformity, ObjectiveMeasurement, Process, QualityObjective, Severity
from ..selectors import action_allowed_actions, last_measurement, nc_allowed_actions


def _name(u) -> str | None:
    return (u.get_full_name() or u.username) if u else None


def _user(self):
    return self.context["request"].user


class ActionSerializer(serializers.ModelSerializer):
    entity_id = serializers.IntegerField(read_only=True)
    nonconformity_id = serializers.UUIDField(read_only=True)
    nonconformity_number = serializers.CharField(source="nonconformity.number", read_only=True, default=None)
    process_code = serializers.CharField(source="process.code", read_only=True, default=None)
    owner_id = serializers.IntegerField(read_only=True)
    owner_name = serializers.SerializerMethodField()
    verified_by_name = serializers.SerializerMethodField()
    overdue = serializers.SerializerMethodField()
    allowed_actions = serializers.SerializerMethodField()

    class Meta:
        model = Action
        fields = ["id", "entity_id", "number", "kind", "nonconformity_id", "nonconformity_number", "process_code",
                  "title", "description", "owner_id", "owner_name", "due_on", "status", "result", "done_at",
                  "verified_by_name", "verified_at", "effective", "verification_comment", "cancel_reason", "overdue",
                  "allowed_actions", "created_at"]
        read_only_fields = fields

    def get_owner_name(self, a) -> str | None:
        return _name(a.owner)

    def get_verified_by_name(self, a) -> str | None:
        return _name(a.verified_by)

    def get_overdue(self, a) -> bool:
        from django.utils import timezone
        return a.status in Action.OPEN and a.due_on < timezone.localdate()

    def get_allowed_actions(self, a) -> list[str]:
        return action_allowed_actions(_user(self), a)


class NonConformitySerializer(serializers.ModelSerializer):
    entity_id = serializers.IntegerField(read_only=True)
    category_id = serializers.IntegerField(read_only=True)
    category_label = serializers.SerializerMethodField()
    process_id = serializers.UUIDField(read_only=True)
    process_label = serializers.SerializerMethodField()
    reporter_name = serializers.SerializerMethodField()
    owner_id = serializers.IntegerField(read_only=True)
    owner_name = serializers.SerializerMethodField()
    allowed_actions = serializers.SerializerMethodField()

    class Meta:
        model = NonConformity
        fields = ["id", "entity_id", "number", "title", "source", "category_id", "category_label", "process_id",
                  "process_label", "severity", "status", "detected_on", "reporter_name", "owner_id", "owner_name",
                  "customer", "allowed_actions", "created_at", "closed_at"]
        read_only_fields = fields

    def get_category_label(self, nc) -> str | None:
        return nc.category.label() if nc.category_id else None

    def get_process_label(self, nc) -> str | None:
        return str(nc.process) if nc.process_id else None

    def get_reporter_name(self, nc) -> str | None:
        return _name(nc.reporter)

    def get_owner_name(self, nc) -> str | None:
        return _name(nc.owner)

    def get_allowed_actions(self, nc) -> list[str]:
        return nc_allowed_actions(_user(self), nc)


class NonConformityDetailSerializer(NonConformitySerializer):
    actions = serializers.SerializerMethodField()

    class Meta(NonConformitySerializer.Meta):
        fields = [*NonConformitySerializer.Meta.fields, "description", "source_ref", "customer_response",
                  "correction", "disposition", "analysis_method", "causes_5m", "root_cause", "cost", "cancel_reason",
                  "actions"]
        read_only_fields = fields

    def get_actions(self, nc) -> list[dict]:
        qs = nc.actions.select_related("owner", "verified_by", "process").order_by("created_at")
        return ActionSerializer(qs, many=True, context=self.context).data


class NcCreateSerializer(serializers.Serializer):
    entity_id = serializers.IntegerField()
    title = serializers.CharField(max_length=200)
    description = serializers.CharField(required=False, allow_blank=True)
    source = serializers.ChoiceField(NonConformity.Source.choices, required=False)
    category_id = serializers.IntegerField(required=False, allow_null=True)
    process_id = serializers.UUIDField(required=False, allow_null=True)
    severity = serializers.ChoiceField(Severity.choices, required=False, allow_null=True)
    detected_on = serializers.DateField(required=False, allow_null=True)
    customer = serializers.CharField(max_length=200, required=False, allow_blank=True)
    correction = serializers.CharField(required=False, allow_blank=True)
    cost = serializers.DecimalField(max_digits=14, decimal_places=2, required=False, allow_null=True, min_value=0)


class NcAnalysisSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200, required=False)
    description = serializers.CharField(required=False, allow_blank=True)
    category_id = serializers.IntegerField(required=False, allow_null=True)
    process_id = serializers.UUIDField(required=False, allow_null=True)
    severity = serializers.ChoiceField(Severity.choices, required=False)
    customer = serializers.CharField(max_length=200, required=False, allow_blank=True)
    customer_response = serializers.CharField(required=False, allow_blank=True)
    correction = serializers.CharField(required=False, allow_blank=True)
    disposition = serializers.ChoiceField(NonConformity.Disposition.choices, required=False, allow_blank=True)
    analysis_method = serializers.ChoiceField(NonConformity.Method.choices, required=False, allow_blank=True)
    causes_5m = serializers.ListField(child=serializers.CharField(), required=False)
    root_cause = serializers.CharField(required=False, allow_blank=True)
    cost = serializers.DecimalField(max_digits=14, decimal_places=2, required=False, allow_null=True, min_value=0)
    owner_id = serializers.IntegerField(required=False)


class ActionCreateSerializer(serializers.Serializer):
    entity_id = serializers.IntegerField(required=False)
    nonconformity_id = serializers.UUIDField(required=False, allow_null=True)
    process_id = serializers.UUIDField(required=False, allow_null=True)
    kind = serializers.ChoiceField(Action.Kind.choices, required=False)
    title = serializers.CharField(max_length=200)
    description = serializers.CharField(required=False, allow_blank=True)
    owner_id = serializers.IntegerField()
    due_on = serializers.DateField(required=False, allow_null=True)


class MeasurementSerializer(serializers.ModelSerializer):
    class Meta:
        model = ObjectiveMeasurement
        fields = ["id", "period_end", "value", "comment"]


class ObjectiveSerializer(serializers.ModelSerializer):
    process_id = serializers.UUIDField(read_only=True)
    last_value = serializers.SerializerMethodField()
    last_period = serializers.SerializerMethodField()
    achieved = serializers.SerializerMethodField()
    measurements = serializers.SerializerMethodField()

    class Meta:
        model = QualityObjective
        fields = ["id", "process_id", "title", "unit_label", "direction", "target", "frequency", "due_on",
                  "is_active", "last_value", "last_period", "achieved", "measurements"]
        read_only_fields = fields

    def _m(self, o):
        return last_measurement(o)

    def get_last_value(self, o) -> str | None:
        m = self._m(o)
        return str(m.value) if m else None

    def get_last_period(self, o):
        m = self._m(o)
        return m.period_end if m else None

    def get_achieved(self, o) -> bool | None:
        m = self._m(o)
        return o.achieved(m.value) if m else None

    def get_measurements(self, o) -> list[dict]:
        return MeasurementSerializer(o.measurements.all()[:12], many=True).data


class ProcessSerializer(serializers.ModelSerializer):
    entity_id = serializers.IntegerField(read_only=True)
    owner_id = serializers.IntegerField(read_only=True)
    owner_name = serializers.SerializerMethodField()
    unit_id = serializers.IntegerField(read_only=True)
    unit_name = serializers.CharField(source="unit.name", read_only=True, default=None)
    objectives = serializers.SerializerMethodField()
    open_ncs = serializers.SerializerMethodField()

    class Meta:
        model = Process
        fields = ["id", "entity_id", "code", "name", "kind", "owner_id", "owner_name", "unit_id", "unit_name",
                  "purpose", "inputs", "outputs", "is_active", "objectives", "open_ncs"]
        read_only_fields = fields

    def get_owner_name(self, p) -> str | None:
        return _name(p.owner)

    def get_objectives(self, p) -> list[dict]:
        return ObjectiveSerializer(p.objectives.filter(is_active=True), many=True).data

    def get_open_ncs(self, p) -> int:
        return p.nonconformities.filter(status__in=NonConformity.OPEN).count()


class ProcessWriteSerializer(serializers.Serializer):
    entity_id = serializers.IntegerField(required=False)
    code = serializers.CharField(max_length=20, required=False)
    name = serializers.CharField(max_length=200, required=False)
    kind = serializers.ChoiceField(Process.Kind.choices, required=False)
    owner_id = serializers.IntegerField(required=False, allow_null=True)
    unit_id = serializers.IntegerField(required=False, allow_null=True)
    purpose = serializers.CharField(required=False, allow_blank=True)
    inputs = serializers.CharField(required=False, allow_blank=True)
    outputs = serializers.CharField(required=False, allow_blank=True)
    is_active = serializers.BooleanField(required=False)


class ReviewSerializer(serializers.ModelSerializer):
    entity_id = serializers.IntegerField(read_only=True)
    decisions = serializers.SerializerMethodField()

    class Meta:
        model = ManagementReview
        fields = ["id", "entity_id", "title", "held_on", "period_start", "period_end", "participants", "status",
                  "conclusions", "decisions", "created_at"]
        read_only_fields = fields

    def get_decisions(self, r) -> list[dict]:
        return [{"id": str(d.id), "text": d.text, "action_id": str(d.action_id) if d.action_id else None,
                 "action_number": d.action.number if d.action_id else None,
                 "action_status": d.action.status if d.action_id else None}
                for d in r.decisions.select_related("action")]
