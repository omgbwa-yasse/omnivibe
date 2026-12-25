"""Serializers: shape only, no business rules (those live in services)."""
from __future__ import annotations

from typing import Any, cast

from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from ..models import Document, DocumentVersion, FilingNode, RetentionRule
from ..selectors import allowed_actions, can_see_confidential


class RetentionRuleSerializer(serializers.ModelSerializer):
    entity_id = serializers.IntegerField(read_only=True)
    nodes_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = RetentionRule
        fields = ["id", "entity_id", "code", "title", "retention_years", "final_action", "legal_reference",
                  "legal_text", "notes", "is_active", "nodes_count"]
        read_only_fields = fields


class RetentionRuleWriteSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=30, required=False)
    title = serializers.CharField(max_length=200, required=False)
    retention_years = serializers.IntegerField(required=False, min_value=0)
    final_action = serializers.ChoiceField(choices=RetentionRule.FinalAction.choices, required=False)
    legal_reference = serializers.CharField(max_length=255, required=False, allow_blank=True)
    legal_text = serializers.CharField(required=False, allow_blank=True)
    notes = serializers.CharField(required=False, allow_blank=True)
    is_active = serializers.BooleanField(required=False)


class FilingNodeSerializer(serializers.ModelSerializer):
    """A heading with its own rule (optional) and the rule that applies (own or inherited from a parent)."""
    entity_id = serializers.IntegerField(read_only=True)
    parent_id = serializers.IntegerField(read_only=True, allow_null=True)
    retention_rule_id = serializers.IntegerField(read_only=True, allow_null=True)
    rule = serializers.SerializerMethodField()
    inherited_rule = serializers.BooleanField(read_only=True)
    has_rule = serializers.BooleanField(read_only=True)
    documents_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = FilingNode
        fields = ["id", "entity_id", "parent_id", "code", "title", "retention_rule_id", "rule", "inherited_rule",
                  "is_active", "has_rule", "documents_count"]
        read_only_fields = fields

    def get_rule(self, node: FilingNode) -> dict | None:
        r = node.effective_rule
        return None if r is None else {"id": r.pk, "code": r.code, "title": r.title,
                                       "retention_years": r.retention_years, "final_action": r.final_action,
                                       "legal_reference": r.legal_reference}


class FilingNodeWriteSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=30, required=False, allow_blank=True)
    title = serializers.CharField(max_length=200, required=False, allow_blank=True)
    parent_id = serializers.IntegerField(required=False, allow_null=True)
    retention_rule_id = serializers.IntegerField(required=False, allow_null=True)
    is_active = serializers.BooleanField(required=False)


class VersionSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.SerializerMethodField()
    available = serializers.SerializerMethodField()

    class Meta:
        model = DocumentVersion
        fields = ["number", "filename", "mime_type", "size", "sha256", "uploaded_at", "uploaded_by_name", "available"]
        read_only_fields = fields

    def get_uploaded_by_name(self, v: DocumentVersion) -> str | None:
        return (v.uploaded_by.get_full_name() or v.uploaded_by.get_username()) if v.uploaded_by else None

    def get_available(self, v: DocumentVersion) -> bool:
        return v.available


class DocumentSerializer(serializers.ModelSerializer):
    entity_id = serializers.IntegerField(read_only=True)
    node_id = serializers.IntegerField(read_only=True)
    node_code = serializers.CharField(source="node.code", read_only=True)
    node_title = serializers.CharField(source="node.title", read_only=True)
    final_action = serializers.SerializerMethodField()
    retention_rule = serializers.SerializerMethodField()
    versions = VersionSerializer(many=True, read_only=True)
    masked = serializers.SerializerMethodField()
    allowed_actions = serializers.SerializerMethodField()
    created_by_name = serializers.SerializerMethodField()
    folder_id = serializers.UUIDField(read_only=True)
    folder_title = serializers.CharField(source="folder.title", read_only=True, default=None)
    type_id = serializers.IntegerField(source="doc_type_id", read_only=True)
    type_name = serializers.CharField(source="doc_type.name", read_only=True, default=None)
    fields_info = serializers.SerializerMethodField()
    producer_id = serializers.IntegerField(read_only=True)
    producer_name = serializers.CharField(source="producer.name", read_only=True, default=None)

    class Meta:
        model = Document
        fields = ["id", "entity_id", "title", "node_id", "node_code", "node_title", "final_action", "retention_rule", "document_date",
                  "confidential", "status", "closed_at", "disposal_due_on", "disposed_at", "disposal_reason",
                  "source_type", "source_id", "source_label", "versions", "masked", "allowed_actions",
                  "created_by_name", "created_at", "updated_at", "folder_id", "folder_title", "type_id",
                  "type_name", "metadata", "fields_info", "producer_id", "producer_name"]
        read_only_fields = fields

    def get_fields_info(self, d: Document):
        from ..services.metadata import form_fields
        return form_fields(d.doc_type, d.metadata) if d.doc_type_id else []

    def _rule(self, d: Document):
        return d.retention_rule or d.node.effective_rule

    def get_final_action(self, d: Document) -> str:
        r = self._rule(d)
        return r.final_action if r else ""

    def get_retention_rule(self, d: Document) -> dict | None:
        r = self._rule(d)
        return None if r is None else {"code": r.code, "title": r.title, "retention_years": r.retention_years,
                                       "legal_reference": r.legal_reference}

    def _cache(self) -> dict:
        return cast(dict[str, Any], self.context).setdefault("_archives_cache", {})

    def _can_see(self, d: Document) -> bool:
        key = ("confidential", d.entity_id, d.confidential)
        cache = self._cache()
        if key not in cache:
            cache[key] = can_see_confidential(self.context["request"].user, d)
        return cache[key]

    def get_masked(self, d: Document) -> bool:
        return not self._can_see(d)

    def get_allowed_actions(self, d: Document) -> list[str]:
        return allowed_actions(self.context["request"].user, d, self._cache())

    def get_created_by_name(self, d: Document) -> str | None:
        return (d.created_by.get_full_name() or d.created_by.get_username()) if d.created_by else None

    def to_representation(self, d: Document) -> dict:
        data = super().to_representation(d)
        if not self._can_see(d):
            data["title"] = str(_("Confidential document"))
            for v in data["versions"]:
                v["filename"] = ""
        return data


class DocumentFileSerializer(serializers.Serializer):
    """A03 input (multipart)."""
    entity_id = serializers.IntegerField()
    node_id = serializers.IntegerField(required=False)  # default: the heading of the folder
    title = serializers.CharField(max_length=255, allow_blank=True)
    document_date = serializers.DateField(required=False, allow_null=True, default=None)
    confidential = serializers.BooleanField(default=False)
    file = serializers.FileField(required=False, allow_empty_file=True)
    folder_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    type_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    metadata = serializers.JSONField(required=False, default=None)
    producer_id = serializers.IntegerField(required=False, allow_null=True, default=None)


class DocumentUpdateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=255, required=False, allow_blank=True)
    node_id = serializers.IntegerField(required=False)
    document_date = serializers.DateField(required=False, allow_null=True)
    confidential = serializers.BooleanField(required=False)
    producer_id = serializers.IntegerField(required=False, allow_null=True)


class VersionUploadSerializer(serializers.Serializer):
    file = serializers.FileField(required=False, allow_empty_file=True)


class DestroySerializer(serializers.Serializer):
    reason = serializers.CharField(allow_blank=True)


class StorageSaveSerializer(serializers.Serializer):
    """Secrets are write-only: blank keeps the stored value."""
    entity_id = serializers.IntegerField()
    provider = serializers.CharField(max_length=30)
    options = serializers.DictField(child=serializers.CharField(allow_blank=True), required=False, default=dict)
    secrets = serializers.DictField(child=serializers.CharField(allow_blank=True), required=False, default=dict)
