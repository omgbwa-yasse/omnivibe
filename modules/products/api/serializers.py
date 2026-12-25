"""Serializers of module 120. The purchase price is masked without products.view_purchase_price."""
from __future__ import annotations

from typing import Any, cast

from rest_framework import serializers

from ..models import Product
from ..selectors import allowed_actions, can_see_purchase


def _ref(obj) -> dict | None:
    return {"id": obj.pk, "code": obj.code, "label": obj.label()} if obj else None


class ProductSerializer(serializers.ModelSerializer):
    unit = serializers.SerializerMethodField()
    category = serializers.SerializerMethodField()
    is_active = serializers.BooleanField(read_only=True)
    allowed_actions = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = ["id", "entity_id", "kind", "code", "name", "description", "category", "unit", "sale_price",
                  "purchase_price", "currency", "barcode", "is_active", "archived_at", "created_at", "updated_at",
                  "allowed_actions"]

    def get_unit(self, p: Product):
        return _ref(p.unit)

    def get_category(self, p: Product):
        return _ref(p.category)

    def _cached(self, name: str, key, compute):
        cache = cast(dict[str, Any], self.context).setdefault(f"_{name}", {})
        if key not in cache:
            cache[key] = compute()
        return cache[key]

    def get_allowed_actions(self, p: Product) -> list[str]:
        user = self.context["request"].user
        return self._cached("actions", (p.entity_id, p.is_active), lambda: allowed_actions(user, p))

    def to_representation(self, p: Product):
        data = super().to_representation(p)
        user = self.context["request"].user
        if not self._cached("purchase", p.entity_id, lambda: can_see_purchase(user, p)):
            data["purchase_price"] = None
        return data


class ProductWriteSerializer(serializers.Serializer):
    entity_id = serializers.IntegerField(required=False)
    kind = serializers.ChoiceField(choices=Product.Kind.choices, required=False)
    code = serializers.CharField(max_length=40, required=False, allow_blank=True)
    name = serializers.CharField(max_length=200, required=False)
    description = serializers.CharField(required=False, allow_blank=True)
    category_id = serializers.IntegerField(required=False, allow_null=True)
    unit_id = serializers.IntegerField(required=False, allow_null=True)
    sale_price = serializers.CharField(required=False, allow_blank=True)
    purchase_price = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    currency = serializers.CharField(max_length=3, required=False, allow_blank=True)
    barcode = serializers.CharField(max_length=64, required=False, allow_blank=True)


class ReferenceSerializer(serializers.Serializer):
    entity_id = serializers.IntegerField()
    code = serializers.CharField(max_length=40)
    label_fr = serializers.CharField(max_length=100)
    label_en = serializers.CharField(max_length=100, required=False, allow_blank=True)
    is_active = serializers.BooleanField(default=True)
