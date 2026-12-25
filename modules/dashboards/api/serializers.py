from __future__ import annotations

from rest_framework import serializers

from omni import indicators

from ..models import Dashboard, IndicatorAlert, Period, Shape
from ..selectors import allowed_actions


def _name(u) -> str | None:
    return (u.get_full_name() or u.username) if u else None


class DashboardSerializer(serializers.ModelSerializer):
    entity_id = serializers.IntegerField(read_only=True)
    owner_id = serializers.IntegerField(read_only=True)
    owner_name = serializers.SerializerMethodField()
    unit_id = serializers.IntegerField(read_only=True)
    unit_name = serializers.CharField(source="unit.name", read_only=True, default=None)
    widget_count = serializers.SerializerMethodField()
    allowed_actions = serializers.SerializerMethodField()

    class Meta:
        model = Dashboard
        fields = ["id", "entity_id", "name", "code", "owner_id", "owner_name", "visibility", "unit_id", "unit_name",
                  "is_entity_default", "archived_at", "widget_count", "allowed_actions", "updated_at",
                  "report_frequency", "report_recipients", "report_last_sent"]
        read_only_fields = fields

    def get_owner_name(self, d) -> str | None:
        return _name(d.owner)

    def get_widget_count(self, d) -> int:
        return d.widgets.count()

    def get_allowed_actions(self, d) -> list[str]:
        return allowed_actions(self.context["request"].user, d)


class WidgetWriteSerializer(serializers.Serializer):
    indicator = serializers.CharField(max_length=100, required=False)
    title = serializers.CharField(max_length=120, required=False, allow_blank=True)
    shape = serializers.ChoiceField(Shape.choices, required=False)
    period = serializers.ChoiceField(Period.choices, required=False)
    width = serializers.IntegerField(min_value=1, max_value=4, required=False)
    target = serializers.DecimalField(max_digits=20, decimal_places=4, required=False, allow_null=True)
    warn_at = serializers.DecimalField(max_digits=20, decimal_places=4, required=False, allow_null=True)
    alert_at = serializers.DecimalField(max_digits=20, decimal_places=4, required=False, allow_null=True)


def indicator_row(i: indicators.Indicator) -> dict:
    return {"code": i.code, "module": i.module, "label": str(i.label), "unit": i.unit, "direction": i.direction,
            "domain": i.domain, "shapes": list(i.shapes), "stock": i.stock, "description": str(i.description)}


class AlertSerializer(serializers.ModelSerializer):
    entity_id = serializers.IntegerField(read_only=True)
    indicator_label = serializers.SerializerMethodField()
    recipient_ids = serializers.SerializerMethodField()
    owner_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = IndicatorAlert
        fields = ["id", "entity_id", "owner_id", "indicator", "indicator_label", "period", "operator", "threshold",
                  "recipient_ids", "is_active", "triggered", "last_value", "last_checked_at", "last_triggered_at"]
        read_only_fields = fields

    def get_indicator_label(self, a) -> str:
        try:
            return str(indicators.get(a.indicator).label)
        except indicators.UnknownIndicator:
            return a.indicator

    def get_recipient_ids(self, a) -> list[int]:
        return [u.pk for u in a.recipients.all()]
