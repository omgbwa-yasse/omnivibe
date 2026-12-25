"""Serializers: shape only, no business rules (those live in services)."""
from __future__ import annotations

from typing import Any, cast

from rest_framework import serializers

from ..models import Contact
from ..selectors import can_see_personal


class ContactSerializer(serializers.ModelSerializer):
    """Read shape. Personal data of people is masked without contacts.view_personal_data."""
    entity_id = serializers.IntegerField(read_only=True)
    company_id = serializers.UUIDField(read_only=True, allow_null=True)
    company_name = serializers.CharField(source="company.name", read_only=True, allow_null=True, default=None)
    merged_into_id = serializers.UUIDField(read_only=True, allow_null=True)
    merged_into_name = serializers.CharField(source="merged_into.name", read_only=True, allow_null=True,
                                             default=None)
    state = serializers.CharField(read_only=True)
    masked = serializers.SerializerMethodField()

    class Meta:
        model = Contact
        fields = ["id", "entity_id", "kind", "name", "company_id", "company_name", "job_title", "email", "phone",
                  "address", "city", "country", "tags", "notes", "state", "archived_at", "merged_into_id",
                  "merged_into_name", "masked", "created_at", "updated_at"]
        read_only_fields = fields

    def _can_see(self, contact: Contact) -> bool:
        cache = cast(dict[str, Any], self.context).setdefault("_personal_cache", {})
        key = (contact.entity_id, contact.kind)
        if key not in cache:
            cache[key] = can_see_personal(self.context["request"].user, contact)
        return cache[key]

    def get_masked(self, contact: Contact) -> bool:
        return not self._can_see(contact)

    def to_representation(self, contact: Contact) -> dict:
        data = super().to_representation(contact)
        if not self._can_see(contact):
            for f in Contact.PERSONAL_FIELDS:
                data[f] = ""
        return data


class ContactDetailSerializer(ContactSerializer):
    allowed_actions = serializers.ListField(child=serializers.CharField(), read_only=True)

    class Meta(ContactSerializer.Meta):
        fields = [*ContactSerializer.Meta.fields, "allowed_actions"]
        read_only_fields = fields


class _Fields(serializers.Serializer):
    name = serializers.CharField(max_length=200, allow_blank=True)
    company_id = serializers.UUIDField(required=False, allow_null=True)
    job_title = serializers.CharField(max_length=120, required=False, allow_blank=True)
    email = serializers.CharField(max_length=254, required=False, allow_blank=True)  # format checked by the model
    phone = serializers.CharField(max_length=40, required=False, allow_blank=True)
    address = serializers.CharField(max_length=255, required=False, allow_blank=True)
    city = serializers.CharField(max_length=120, required=False, allow_blank=True)
    country = serializers.CharField(max_length=2, required=False, allow_blank=True)
    tags = serializers.ListField(child=serializers.CharField(max_length=50), required=False)
    notes = serializers.CharField(required=False, allow_blank=True)


class ContactCreateSerializer(_Fields):
    """A01 input."""
    entity_id = serializers.IntegerField()
    kind = serializers.ChoiceField(choices=Contact.Kind.choices)
    allow_duplicate = serializers.BooleanField(default=False)


class ContactUpdateSerializer(_Fields):
    """A03 input (partial)."""


class MergeSerializer(serializers.Serializer):
    absorbed_id = serializers.UUIDField()
