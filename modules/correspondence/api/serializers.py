"""Serializers: shape only, no business rules (those live in services)."""
from __future__ import annotations

from typing import Any, cast

from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from omni.core.serializers import HistorySerializer

from ..models import Mail
from ..selectors import can_see_confidential, reply_of


class MailSerializer(serializers.ModelSerializer):
    """Read shape. Subject and summary are masked on confidential mail without the right."""
    entity_id = serializers.IntegerField(read_only=True)
    correspondent_id = serializers.UUIDField(read_only=True)
    correspondent_name = serializers.CharField(source="correspondent.name", read_only=True)
    assigned_unit_id = serializers.IntegerField(read_only=True, allow_null=True)
    assigned_unit_name = serializers.CharField(source="assigned_unit.name", read_only=True, allow_null=True,
                                               default=None)
    in_reply_to_id = serializers.UUIDField(read_only=True, allow_null=True)
    in_reply_to_number = serializers.CharField(source="in_reply_to.number", read_only=True, allow_null=True,
                                               default=None)
    reply_id = serializers.SerializerMethodField()
    reply_number = serializers.SerializerMethodField()
    overdue = serializers.BooleanField(read_only=True)
    masked = serializers.SerializerMethodField()

    class Meta:
        model = Mail
        fields = ["id", "entity_id", "number", "direction", "date", "correspondent_id", "correspondent_name",
                  "subject", "their_reference", "channel", "priority", "confidential", "status",
                  "assigned_unit_id", "assigned_unit_name", "due_on", "in_reply_to_id", "in_reply_to_number",
                  "reply_id", "reply_number", "summary", "has_digital_copy", "dismissal_reason", "closed_at",
                  "overdue", "masked",
                  "created_at", "updated_at"]
        read_only_fields = fields

    def _can_see(self, mail: Mail) -> bool:
        # Cached per (entity, unit) for the request: lists do not query rights once per row.
        cache = cast(dict[str, Any], self.context).setdefault("_confidential_cache", {})
        key = (mail.entity_id, mail.assigned_unit_id, mail.confidential)
        if key not in cache:
            cache[key] = can_see_confidential(self.context["request"].user, mail)
        return cache[key]

    def get_reply_id(self, mail: Mail) -> str | None:
        reply = reply_of(mail)
        return str(reply.id) if reply else None

    def get_reply_number(self, mail: Mail) -> str | None:
        reply = reply_of(mail)
        return reply.number if reply else None

    def get_masked(self, mail: Mail) -> bool:
        return not self._can_see(mail)

    def to_representation(self, mail: Mail) -> dict:
        data = super().to_representation(mail)
        if not self._can_see(mail):
            data["subject"] = str(_("Confidential mail"))
            data["summary"] = ""
        return data


class MailDetailSerializer(MailSerializer):
    allowed_actions = serializers.ListField(child=serializers.CharField(), read_only=True)

    class Meta(MailSerializer.Meta):
        fields = [*MailSerializer.Meta.fields, "allowed_actions"]
        read_only_fields = fields


class MailCreateSerializer(serializers.Serializer):
    """A01 / A02 input."""
    entity_id = serializers.IntegerField()
    direction = serializers.ChoiceField(choices=Mail.Direction.choices)
    date = serializers.DateField(required=False)
    correspondent_id = serializers.UUIDField(allow_null=True)
    subject = serializers.CharField(max_length=255, allow_blank=True)
    their_reference = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    channel = serializers.ChoiceField(choices=Mail.Channel.choices, default=Mail.Channel.POST)
    priority = serializers.ChoiceField(choices=Mail.Priority.choices, default=Mail.Priority.NORMAL)
    confidential = serializers.BooleanField(default=False)
    summary = serializers.CharField(required=False, allow_blank=True, default="")
    assigned_unit_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    due_on = serializers.DateField(required=False, allow_null=True, default=None)
    has_digital_copy = serializers.BooleanField(default=False)


class MailUpdateSerializer(serializers.Serializer):
    """A10 input: only correctable fields; anything else is rejected by the service."""
    subject = serializers.CharField(max_length=255, required=False)
    correspondent_id = serializers.UUIDField(required=False)
    their_reference = serializers.CharField(max_length=100, required=False, allow_blank=True)
    summary = serializers.CharField(required=False, allow_blank=True)
    priority = serializers.ChoiceField(choices=Mail.Priority.choices, required=False)
    confidential = serializers.BooleanField(required=False)
    channel = serializers.ChoiceField(choices=Mail.Channel.choices, required=False)
    has_digital_copy = serializers.BooleanField(required=False)


class AssignSerializer(serializers.Serializer):
    unit_id = serializers.IntegerField()
    due_on = serializers.DateField(required=False, allow_null=True)


class DueDateSerializer(serializers.Serializer):
    due_on = serializers.DateField(allow_null=True)


class AnswerSerializer(serializers.Serializer):
    subject = serializers.CharField(max_length=255, allow_blank=True)
    date = serializers.DateField(required=False)
    channel = serializers.ChoiceField(choices=Mail.Channel.choices, default=Mail.Channel.POST)
    their_reference = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    summary = serializers.CharField(required=False, allow_blank=True, default="")


class DismissSerializer(serializers.Serializer):
    reason = serializers.CharField(allow_blank=True)


__all__ = ["HistorySerializer"]  # re-exported for the views of this module
