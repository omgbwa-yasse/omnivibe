"""Serializers: shape only. The licence key is returned only to licence managers."""
from __future__ import annotations

from rest_framework import serializers

from omni.core.permissions import has_perm

from .. import permissions as perms
from ..models import Asset, Level, License, Ticket
from ..selectors import seats_used, ticket_allowed_actions, visible_comments


def _name(user) -> str | None:
    return (user.get_full_name() or user.get_username()) if user else None


class TicketSerializer(serializers.ModelSerializer):
    entity_id = serializers.IntegerField(read_only=True)
    category_id = serializers.IntegerField(read_only=True, allow_null=True)
    category_label = serializers.SerializerMethodField()
    requester_id = serializers.IntegerField(read_only=True)
    requester_name = serializers.SerializerMethodField()
    assignee_id = serializers.IntegerField(read_only=True, allow_null=True)
    assignee_name = serializers.SerializerMethodField()
    team_id = serializers.IntegerField(read_only=True, allow_null=True)
    team_name = serializers.CharField(source="team.name", read_only=True, default=None)
    asset_id = serializers.UUIDField(read_only=True, allow_null=True)
    asset_label = serializers.SerializerMethodField()
    breached = serializers.BooleanField(read_only=True)
    allowed_actions = serializers.SerializerMethodField()

    class Meta:
        model = Ticket
        fields = ["id", "entity_id", "number", "kind", "title", "status", "priority", "impact", "urgency",
                  "category_id", "category_label", "requester_id", "requester_name", "assignee_id", "assignee_name",
                  "team_id", "team_name", "asset_id", "asset_label", "response_due", "resolution_due", "breached",
                  "created_at", "allowed_actions"]
        read_only_fields = fields

    def get_category_label(self, t) -> str | None:
        return t.category.label() if t.category_id else None

    def get_requester_name(self, t) -> str | None:
        return _name(t.requester)

    def get_assignee_name(self, t) -> str | None:
        return _name(t.assignee)

    def get_asset_label(self, t) -> str | None:
        return str(t.asset) if t.asset_id else None

    def get_allowed_actions(self, t) -> list[str]:
        return ticket_allowed_actions(self.context["request"].user, t)


class TicketDetailSerializer(TicketSerializer):
    comments = serializers.SerializerMethodField()

    class Meta(TicketSerializer.Meta):
        fields = [*TicketSerializer.Meta.fields, "description", "first_response_at", "waited_minutes", "resolved_at",
                  "closed_at", "resolution", "satisfaction", "satisfaction_comment", "cancel_reason", "reopen_count",
                  "comments"]
        read_only_fields = fields

    def get_comments(self, t) -> list[dict]:
        """RG06 — internal comments filtered for the requester."""
        return [{"id": str(c.id), "author": _name(c.author), "body": c.body, "internal": c.internal,
                 "created_at": c.created_at} for c in visible_comments(self.context["request"].user, t)]


class TicketCreateSerializer(serializers.Serializer):
    entity_id = serializers.IntegerField()
    title = serializers.CharField(max_length=200, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    kind = serializers.ChoiceField(choices=Ticket.Kind.choices, default=Ticket.Kind.INCIDENT)
    category_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    impact = serializers.ChoiceField(choices=Level.choices, default=Level.LOW)
    urgency = serializers.ChoiceField(choices=Level.choices, default=Level.LOW)
    asset_id = serializers.UUIDField(required=False, allow_null=True, default=None)


class AssignSerializer(serializers.Serializer):
    assignee_id = serializers.IntegerField(allow_null=True)
    team_id = serializers.IntegerField(required=False, allow_null=True, default=None)


class CommentSerializer(serializers.Serializer):
    body = serializers.CharField(allow_blank=True)
    internal = serializers.BooleanField(default=False)


class TextSerializer(serializers.Serializer):
    text = serializers.CharField(allow_blank=True)


class CloseSerializer(serializers.Serializer):
    satisfaction = serializers.IntegerField(required=False, allow_null=True, default=None)
    comment = serializers.CharField(required=False, allow_blank=True, default="")


class AssetSerializer(serializers.ModelSerializer):
    entity_id = serializers.IntegerField(read_only=True)
    type_id = serializers.IntegerField(read_only=True)
    type_label = serializers.SerializerMethodField()
    holder_id = serializers.IntegerField(read_only=True, allow_null=True)
    holder_name = serializers.SerializerMethodField()
    unit_id = serializers.IntegerField(read_only=True, allow_null=True)

    class Meta:
        model = Asset
        fields = ["id", "entity_id", "tag", "name", "type_id", "type_label", "status", "status_reason",
                  "serial_number", "manufacturer", "model_ref", "hostname", "os", "purchase_date", "purchase_cost",
                  "warranty_until", "holder_id", "holder_name", "unit_id", "location", "notes", "retired_on"]
        read_only_fields = fields

    def get_type_label(self, a) -> str:
        return a.type.label()

    def get_holder_name(self, a) -> str | None:
        return _name(a.holder)


class AssetWriteSerializer(serializers.Serializer):
    entity_id = serializers.IntegerField(required=False)
    name = serializers.CharField(max_length=200, required=False)
    type_id = serializers.IntegerField(required=False)
    serial_number = serializers.CharField(required=False, allow_blank=True)
    manufacturer = serializers.CharField(required=False, allow_blank=True)
    model_ref = serializers.CharField(required=False, allow_blank=True)
    hostname = serializers.CharField(required=False, allow_blank=True)
    os = serializers.CharField(required=False, allow_blank=True)
    purchase_date = serializers.DateField(required=False, allow_null=True)
    purchase_cost = serializers.DecimalField(max_digits=14, decimal_places=2, required=False, allow_null=True)
    warranty_until = serializers.DateField(required=False, allow_null=True)
    unit_id = serializers.IntegerField(required=False, allow_null=True)
    location = serializers.CharField(required=False, allow_blank=True)
    notes = serializers.CharField(required=False, allow_blank=True)


class LicenseSerializer(serializers.ModelSerializer):
    entity_id = serializers.IntegerField(read_only=True)
    software_id = serializers.UUIDField(read_only=True)
    software_name = serializers.CharField(source="software.name", read_only=True)
    publisher = serializers.CharField(source="software.publisher", read_only=True)
    used = serializers.SerializerMethodField()
    expired = serializers.BooleanField(read_only=True)
    license_key = serializers.SerializerMethodField()
    seats_detail = serializers.SerializerMethodField()

    class Meta:
        model = License
        fields = ["id", "entity_id", "software_id", "software_name", "publisher", "kind", "seats", "used", "cost",
                  "starts_on", "expires_on", "expired", "vendor", "notes", "license_key", "seats_detail"]
        read_only_fields = fields

    def get_used(self, lic) -> int:
        return seats_used(lic)

    def get_license_key(self, lic) -> str | None:
        """Sensitive: only for holders of manage_licenses."""
        user = self.context["request"].user
        return lic.license_key if has_perm(user, perms.MANAGE_LICENSES, entity_id=lic.entity_id) else None

    def get_seats_detail(self, lic) -> list[dict]:
        return [{"id": str(s.id), "user": _name(s.user), "asset": str(s.asset) if s.asset_id else None,
                 "assigned_on": s.assigned_on}
                for s in lic.seat_assignments.filter(released_on__isnull=True).select_related("user", "asset")]


class LicenseCreateSerializer(serializers.Serializer):
    entity_id = serializers.IntegerField()
    software_name = serializers.CharField(max_length=200)
    publisher = serializers.CharField(required=False, allow_blank=True, default="")
    kind = serializers.ChoiceField(choices=License.Kind.choices, default=License.Kind.PER_USER)
    seats = serializers.IntegerField(min_value=1, default=1)
    license_key = serializers.CharField(required=False, allow_blank=True, default="")
    cost = serializers.DecimalField(max_digits=14, decimal_places=2, required=False, allow_null=True, default=None)
    starts_on = serializers.DateField(required=False, allow_null=True, default=None)
    expires_on = serializers.DateField(required=False, allow_null=True, default=None)
    vendor = serializers.CharField(required=False, allow_blank=True, default="")
