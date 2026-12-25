from __future__ import annotations

from rest_framework import serializers

from .. import formula
from ..models import (
    Declaration,
    EmployerRegistration,
    PayItem,
    PayItemVersion,
    PayPeriod,
    Payslip,
    PayslipLine,
    Recall,
    VariableElement,
)


class PeriodSerializer(serializers.ModelSerializer):
    label = serializers.SerializerMethodField()

    class Meta:
        model = PayPeriod
        fields = ["id", "label", "starts_on", "ends_on", "payment_date", "status", "calculated_at", "validated_at",
                  "closed_at"]

    def get_label(self, p) -> str:
        return f"{p.starts_on:%Y-%m}"


class PayslipSerializer(serializers.ModelSerializer):
    employee_id = serializers.UUIDField(read_only=True)
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    employee_number = serializers.CharField(source="employee.number", read_only=True)
    period_label = serializers.SerializerMethodField()
    period_status = serializers.CharField(source="period.status", read_only=True)

    class Meta:
        model = Payslip
        fields = ["id", "employee_id", "employee_name", "employee_number", "period_id", "period_label",
                  "period_status", "kind", "number", "paid_days", "gross", "deductions", "net", "employer_charges",
                  "bases", "content_hash", "distributed_at"]

    def get_period_label(self, p) -> str:
        return f"{p.period.starts_on:%Y-%m}"


class LineSerializer(serializers.ModelSerializer):
    class Meta:
        model = PayslipLine
        fields = ["code", "label", "kind", "printable", "base", "quantity", "rate", "employer_rate", "amount",
                  "employer_amount", "trace"]


class VariableSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    item_code = serializers.CharField(source="item.code", read_only=True)
    item_name = serializers.CharField(source="item.name", read_only=True)

    class Meta:
        model = VariableElement
        fields = ["id", "employee_id", "employee_name", "item_id", "item_code", "item_name", "quantity", "rate",
                  "amount", "source", "note"]


class RecallSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    origin_label = serializers.CharField(source="origin.__str__", read_only=True)
    target_label = serializers.CharField(source="target.__str__", read_only=True)

    class Meta:
        model = Recall
        fields = ["id", "employee_id", "employee_name", "origin_label", "target_label", "reason", "differences",
                  "created_at"]


class DeclarationSerializer(serializers.ModelSerializer):
    code = serializers.CharField(source="declaration_type.code", read_only=True)
    name = serializers.CharField(source="declaration_type.name", read_only=True)

    class Meta:
        model = Declaration
        fields = ["id", "code", "name", "due_on", "totals", "filed_at"]


class ItemSerializer(serializers.ModelSerializer):
    agency_code = serializers.CharField(source="agency.code", default="", read_only=True)

    class Meta:
        model = PayItem
        fields = ["id", "code", "name", "kind", "order", "printable", "rounding", "is_active", "is_system",
                  "agency_code"]
        read_only_fields = ["is_system", "is_active"]

    def validate_code(self, value: str) -> str:
        value = value.strip().upper()
        if not formula.CODE.match(value):
            raise serializers.ValidationError("Capital letters, digits and _ only.")
        return value


class VersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = PayItemVersion
        fields = ["valid_from", "valid_to", "base", "rate", "amount", "employer_rate", "employer_amount", "bases",
                  "account_debit", "account_credit", "source"]


class RegistrationSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmployerRegistration
        fields = ["social_number", "tax_id", "family_regime", "risk_class"]
