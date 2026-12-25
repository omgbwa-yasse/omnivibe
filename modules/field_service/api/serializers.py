from __future__ import annotations

from rest_framework import serializers

from ..models import Intervention, ServiceSite, Technician
from ..selectors import allowed_actions, minutes, sees_personal


def _name(u) -> str | None:
    return (u.get_full_name() or u.username) if u else None


class SiteSerializer(serializers.ModelSerializer):
    entity_id = serializers.IntegerField(read_only=True)
    customer_id = serializers.UUIDField(read_only=True)
    customer_name = serializers.CharField(source="customer.name", read_only=True)

    class Meta:
        model = ServiceSite
        fields = ["id", "entity_id", "customer_id", "customer_name", "name", "address", "city", "latitude",
                  "longitude", "access_notes", "phone", "is_active"]
        read_only_fields = fields


class TechnicianSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(read_only=True)
    name = serializers.SerializerMethodField()
    unit_id = serializers.IntegerField(read_only=True)
    unit_name = serializers.CharField(source="unit.name", read_only=True, default=None)

    class Meta:
        model = Technician
        fields = ["id", "user_id", "name", "unit_id", "unit_name", "skills", "color", "is_active"]
        read_only_fields = fields

    def get_name(self, t) -> str:
        return _name(t.user)


PERSONAL = ("address", "city", "latitude", "longitude", "access_notes", "phone")


class InterventionSerializer(serializers.ModelSerializer):
    entity_id = serializers.IntegerField(read_only=True)
    customer_id = serializers.UUIDField(read_only=True)
    customer_name = serializers.CharField(source="customer.name", read_only=True)
    site_id = serializers.UUIDField(read_only=True)
    site_name = serializers.CharField(source="site.name", read_only=True)
    city = serializers.CharField(source="site.city", read_only=True)
    type_id = serializers.IntegerField(read_only=True)
    type_label = serializers.SerializerMethodField()
    technician_id = serializers.IntegerField(read_only=True)
    technician_name = serializers.SerializerMethodField()
    requester_name = serializers.SerializerMethodField()
    allowed_actions = serializers.SerializerMethodField()

    class Meta:
        model = Intervention
        fields = ["id", "entity_id", "number", "title", "priority", "status", "customer_id", "customer_name",
                  "site_id", "site_name", "city", "type_id", "type_label", "technician_id", "technician_name",
                  "requester_name", "wanted_by", "scheduled_start", "scheduled_end", "attempts", "arrived_far",
                  "allowed_actions", "created_at"]
        read_only_fields = fields

    def get_type_label(self, i) -> str:
        return i.type.label()

    def get_technician_name(self, i) -> str | None:
        return _name(i.technician)

    def get_requester_name(self, i) -> str | None:
        return _name(i.requester)

    def get_allowed_actions(self, i) -> list[str]:
        return allowed_actions(self.context["request"].user, i)


class InterventionDetailSerializer(InterventionSerializer):
    site = serializers.SerializerMethodField()
    checklist = serializers.SerializerMethodField()
    parts = serializers.SerializerMethodField()
    visits = serializers.SerializerMethodField()
    times = serializers.SerializerMethodField()
    signature_image = serializers.SerializerMethodField()
    arrival = serializers.SerializerMethodField()

    class Meta(InterventionSerializer.Meta):
        fields = [*InterventionSerializer.Meta.fields, "description", "source", "site", "travel_started_at",
                  "arrived_at", "arrival", "finished_at", "report", "checklist", "parts", "signed_by",
                  "signature_image", "signed_at", "customer_absent_reason", "report_hash", "billable", "times",
                  "invoice_ref",
                  "cancel_reason", "closed_at", "visits"]
        read_only_fields = fields

    def _personal(self, i) -> bool:
        return sees_personal(self.context["request"].user, i)

    def get_site(self, i) -> dict:
        """RG10 — personal fields masked for the requester."""
        out = {"id": str(i.site_id), "name": i.site.name, "city": i.site.city, "masked": not self._personal(i)}
        if self._personal(i):
            out.update({f: getattr(i.site, f) for f in PERSONAL})
            out["latitude"] = str(out["latitude"]) if out["latitude"] is not None else None
            out["longitude"] = str(out["longitude"]) if out["longitude"] is not None else None
            out["customer_phone"] = i.customer.phone
        return out

    def get_checklist(self, i) -> list[dict]:
        return [{**p, "answer": i.checklist_answers.get(p["key"])} for p in i.type.checklist]

    def get_parts(self, i) -> list[dict]:
        return [{"id": str(p.id), "label": p.label, "quantity": str(p.quantity),
                 "unit_cost": str(p.unit_cost) if p.unit_cost is not None else None,
                 "product_id": str(p.product_id) if p.product_id else None, "stock_moved": p.stock_moved}
                for p in i.parts.all()]

    def get_visits(self, i) -> list[dict]:
        return [{"at": v.at, "outcome": v.outcome, "technician": _name(v.technician),
                 "reason": v.reason.label() if v.reason_id else None, "comment": v.comment}
                for v in i.visits.select_related("technician", "reason")]

    def get_times(self, i) -> dict:
        travel, work = minutes(i)
        return {"travel_minutes": travel, "work_minutes": work}

    def get_signature_image(self, i) -> str | None:
        return i.signature_image or None if self._personal(i) else None

    def get_arrival(self, i) -> dict | None:
        if not self._personal(i) or i.arrival_lat is None:
            return None
        return {"latitude": str(i.arrival_lat), "longitude": str(i.arrival_lng)}


class RequestSerializer(serializers.Serializer):
    entity_id = serializers.IntegerField()
    customer_id = serializers.UUIDField()
    type_id = serializers.IntegerField()
    title = serializers.CharField(max_length=200, allow_blank=True)
    site_id = serializers.UUIDField(required=False, allow_null=True)
    site = serializers.DictField(required=False)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    priority = serializers.CharField(required=False, default="normal")
    wanted_by = serializers.DateField(required=False, allow_null=True)


class ScheduleSerializer(serializers.Serializer):
    technician_id = serializers.IntegerField()
    start = serializers.DateTimeField()
    end = serializers.DateTimeField(required=False, allow_null=True)


class CompleteSerializer(serializers.Serializer):
    report = serializers.CharField(allow_blank=True)
    checklist = serializers.DictField(required=False, default=dict)
    parts = serializers.ListField(child=serializers.DictField(), required=False, default=list)
    signed_by = serializers.CharField(required=False, allow_blank=True, default="")
    signature = serializers.CharField(required=False, allow_blank=True, default="")
    customer_absent_reason = serializers.CharField(required=False, allow_blank=True, default="")
    occurred_at = serializers.CharField(required=False, allow_blank=True, default="")  # offline mode
