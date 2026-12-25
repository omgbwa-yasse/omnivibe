"""Serializers of module 31: shape only (rules live in services). Sensitive fields are removed unless allowed."""
from __future__ import annotations

from typing import Any, cast

from rest_framework import serializers

from .. import models as m
from ..models import SENSITIVE_FIELDS
from ..selectors import employee_actions


def _name(user) -> str | None:
    return (user.get_full_name() or user.get_username()) if user else None


class EmployeeSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    entity_id = serializers.IntegerField(read_only=True)
    employee_type_id = serializers.UUIDField(read_only=True)
    employee_type_name = serializers.CharField(source="employee_type.name", read_only=True)
    unit_id = serializers.IntegerField(read_only=True, allow_null=True)
    unit_name = serializers.CharField(source="unit.name", read_only=True, default=None)
    job_id = serializers.UUIDField(read_only=True, allow_null=True)
    job_name = serializers.CharField(source="job.name", read_only=True, default=None)
    user_id = serializers.IntegerField(read_only=True, allow_null=True)
    allowed_actions = serializers.SerializerMethodField()

    class Meta:
        model = m.Employee
        exclude = ["employee_type", "unit", "job", "user", "entity", "created_by", "updated_by"]

    def get_allowed_actions(self, e: m.Employee) -> list[str]:
        cache = cast(dict[str, Any], self.context).setdefault("_actions_cache", {})
        return employee_actions(self.context["request"].user, e, cache)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if not self.context.get("with_sensitive"):
            for f in SENSITIVE_FIELDS:
                data.pop(f, None)
        return data


class EmployeeWriteSerializer(serializers.ModelSerializer):
    employee_type_id = serializers.PrimaryKeyRelatedField(source="employee_type",
                                                          queryset=m.EmployeeType.objects.all(), required=False)
    user_id = serializers.IntegerField(required=False, allow_null=True)

    class Meta:
        model = m.Employee
        fields = ["employee_type_id", "last_name", "first_names", "usage_name", "sex", "birth_date", "birth_place",
                  "nationality", "second_nationality", "marital_status", "education_level", "languages", "address",
                  "phone", "personal_email", "work_email", "work_phone", "social_security_number", "id_type",
                  "id_number", "id_expires_on", "bank_name", "bank_account", "mobile_money", "user_id", "party_id",
                  "metadata", "tags"]
        extra_kwargs = {f: {"required": False} for f in fields}


class EmployeeCreateSerializer(EmployeeWriteSerializer):
    entity_id = serializers.IntegerField()
    confirm_not_duplicate = serializers.CharField(required=False, allow_blank=True, default="")

    class Meta(EmployeeWriteSerializer.Meta):
        fields = ["entity_id", "confirm_not_duplicate", *EmployeeWriteSerializer.Meta.fields]


class DependentSerializer(serializers.ModelSerializer):
    class Meta:
        model = m.Dependent
        fields = ["id", "relation", "last_name", "first_names", "sex", "birth_date", "dependent_from",
                  "dependent_until", "in_school", "disabled"]


class EmergencyContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = m.EmergencyContact
        fields = ["id", "name", "relation", "phone"]


class ContractSerializer(serializers.ModelSerializer):
    employee_id = serializers.UUIDField(read_only=True)
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    contract_type_id = serializers.UUIDField(read_only=True)
    contract_type_name = serializers.CharField(source="contract_type.name", read_only=True)
    contract_kind = serializers.CharField(source="contract_type.kind", read_only=True)
    job_id = serializers.UUIDField(read_only=True)
    job_name = serializers.CharField(source="job.name", read_only=True)
    unit_id = serializers.IntegerField(read_only=True)
    unit_name = serializers.CharField(source="unit.name", read_only=True)
    position_id = serializers.IntegerField(read_only=True, allow_null=True)
    agreement_id = serializers.UUIDField(read_only=True, allow_null=True)
    renewal_of_id = serializers.UUIDField(read_only=True, allow_null=True)
    has_file = serializers.SerializerMethodField()

    class Meta:
        model = m.Contract
        exclude = ["employee", "contract_type", "job", "unit", "position", "agreement", "renewal_of", "entity",
                   "created_by", "updated_by", "file"]

    def get_has_file(self, c: m.Contract) -> bool:
        return bool(c.file)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if not self.context.get("with_sensitive"):
            data.pop("base_salary", None)
        return data


class ContractWriteSerializer(serializers.Serializer):
    contract_type_id = serializers.UUIDField()
    starts_on = serializers.DateField()
    ends_on = serializers.DateField(required=False, allow_null=True)
    job_id = serializers.UUIDField()
    unit_id = serializers.IntegerField()
    position_id = serializers.IntegerField(required=False, allow_null=True)
    work_location = serializers.CharField(required=False, allow_blank=True)
    agreement_id = serializers.UUIDField(required=False, allow_null=True)
    category = serializers.CharField(required=False, allow_blank=True)
    step = serializers.CharField(required=False, allow_blank=True)
    base_salary = serializers.DecimalField(max_digits=14, decimal_places=2)
    currency = serializers.CharField(required=False, allow_blank=True, max_length=3)
    weekly_hours = serializers.DecimalField(max_digits=5, decimal_places=2)
    probation_end = serializers.DateField(required=False, allow_null=True)
    clauses = serializers.CharField(required=False, allow_blank=True)
    visa_date = serializers.DateField(required=False, allow_null=True)
    visa_reference = serializers.CharField(required=False, allow_blank=True)


class AmendmentSerializer(serializers.ModelSerializer):
    contract_id = serializers.UUIDField(read_only=True)
    job_id = serializers.UUIDField(allow_null=True, required=False)
    unit_id = serializers.IntegerField(allow_null=True, required=False)
    position_id = serializers.IntegerField(allow_null=True, required=False)

    class Meta:
        model = m.ContractAmendment
        fields = ["id", "contract_id", "number", "kind", "status", "effective_on", "base_salary", "category", "step",
                  "job_id", "unit_id", "position_id", "weekly_hours", "ends_on", "note", "signed_on", "applied_at",
                  "retroactive", "created_at"]
        read_only_fields = ["id", "contract_id", "number", "status", "signed_on", "applied_at", "retroactive",
                            "created_at"]


class SuspensionSerializer(serializers.ModelSerializer):
    reason_name = serializers.CharField(source="reason.name", read_only=True)
    reason_id = serializers.UUIDField()

    class Meta:
        model = m.ContractSuspension
        fields = ["id", "reason_id", "reason_name", "starts_on", "planned_end", "ended_on", "status", "note"]
        read_only_fields = ["id", "ended_on", "status"]


class MovementSerializer(serializers.ModelSerializer):
    employee_id = serializers.UUIDField(read_only=True)
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    unit_id = serializers.IntegerField(allow_null=True, required=False)
    position_id = serializers.IntegerField(allow_null=True, required=False)
    job_id = serializers.UUIDField(allow_null=True, required=False)
    target_entity_id = serializers.IntegerField(allow_null=True, required=False)
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = m.CareerMovement
        fields = ["id", "employee_id", "employee_name", "kind", "status", "effective_on", "ends_on", "unit_id",
                  "position_id", "job_id", "category", "step", "base_salary", "weekly_hours", "target_entity_id",
                  "target_organisation", "reason", "previous", "rejection_reason", "system_proposal", "applied_at",
                  "created_by_name", "created_at"]
        read_only_fields = ["id", "employee_id", "employee_name", "status", "previous", "rejection_reason",
                            "system_proposal", "applied_at", "created_by_name", "created_at"]

    def get_created_by_name(self, mv) -> str | None:
        return _name(mv.created_by)


class AssignmentSerializer(serializers.ModelSerializer):
    unit_name = serializers.CharField(source="unit.name", read_only=True)
    job_name = serializers.CharField(source="job.name", read_only=True, default=None)
    position_title = serializers.CharField(source="position.title", read_only=True, default=None)

    class Meta:
        model = m.JobAssignment
        fields = ["id", "kind", "unit_id", "unit_name", "position_id", "position_title", "job_id", "job_name",
                  "starts_on", "ends_on", "note"]


class ExitSerializer(serializers.ModelSerializer):
    employee_id = serializers.UUIDField(read_only=True)
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    reason_id = serializers.UUIDField()
    reason_name = serializers.CharField(source="reason.name", read_only=True)
    contract_number = serializers.CharField(source="contract.number", read_only=True)

    class Meta:
        model = m.Exit
        fields = ["id", "employee_id", "employee_name", "contract_number", "reason_id", "reason_name", "status",
                  "notified_on", "proposed_notice_days", "notice_days", "notice_override_reason", "effective_on",
                  "motive", "rehireable", "rehire_note", "cancel_reason", "created_at"]
        read_only_fields = ["id", "status", "proposed_notice_days", "cancel_reason", "created_at"]
        extra_kwargs = {"effective_on": {"required": False}, "notice_days": {"required": False}}


class DocumentSerializer(serializers.ModelSerializer):
    document_type_id = serializers.UUIDField(read_only=True)
    document_type_name = serializers.CharField(source="document_type.name", read_only=True)
    expired = serializers.SerializerMethodField()

    class Meta:
        model = m.EmployeeDocument
        fields = ["id", "document_type_id", "document_type_name", "original_name", "size", "content_type",
                  "reference", "issued_on", "expires_on", "status", "expired", "created_at"]

    def get_expired(self, d) -> bool:
        from django.utils import timezone
        return bool(d.expires_on and d.expires_on < timezone.localdate())


class DocumentUploadSerializer(serializers.Serializer):
    document_type_id = serializers.UUIDField()
    file = serializers.FileField()
    reference = serializers.CharField(required=False, allow_blank=True, default="")
    issued_on = serializers.DateField(required=False, allow_null=True, default=None)
    expires_on = serializers.DateField(required=False, allow_null=True, default=None)


class ChecklistItemSerializer(serializers.ModelSerializer):
    done_by_name = serializers.SerializerMethodField()

    class Meta:
        model = m.ChecklistItem
        fields = ["id", "code", "label", "due_on", "done_on", "done_by_name", "note", "task_id"]

    def get_done_by_name(self, item) -> str | None:
        return _name(item.done_by)


class ChecklistRunSerializer(serializers.ModelSerializer):
    items = ChecklistItemSerializer(many=True, read_only=True)
    template_name = serializers.CharField(source="template.name", read_only=True)

    class Meta:
        model = m.ChecklistRun
        fields = ["id", "kind", "template_name", "reference_date", "status", "items"]


class ReasonSerializer(serializers.Serializer):
    reason = serializers.CharField(allow_blank=True)


class DateSerializer(serializers.Serializer):
    date = serializers.DateField(required=False, allow_null=True, default=None)


def reference_serializer(model_cls):
    """ModelSerializer for any reference model (F01, F02, F21), entity and audit fields hidden."""
    class Meta:
        model = model_cls
        exclude = ["entity", "created_by", "updated_by"]
        read_only_fields = ["is_system"] if hasattr(model_cls, "is_system") else []

    return type(f"{model_cls.__name__}Serializer", (serializers.ModelSerializer,), {"Meta": Meta})
