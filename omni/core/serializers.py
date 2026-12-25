"""Serializers shared by every module API."""
from __future__ import annotations

from rest_framework import serializers


class HistorySerializer(serializers.Serializer):
    """One line of the audit journal (module 6), as shown in a record's history."""
    at = serializers.DateTimeField()
    action = serializers.CharField()
    actor = serializers.SerializerMethodField()
    # Not named `data`: that name is the serializer's own output property.
    details = serializers.JSONField(source="data")

    def get_actor(self, entry) -> str | None:
        return entry.actor.get_full_name() or entry.actor.get_username() if entry.actor else None
