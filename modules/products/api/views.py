"""Thin views of module 120: validate, call a service or selector, serialize."""
from __future__ import annotations

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from omni.core.audit import history
from omni.core.pagination import OmniPagination
from omni.core.permissions import accessible_entities, has_perm
from omni.core.serializers import HistorySerializer

from .. import permissions as perms
from .. import selectors, services
from ..models import ProductCategory, UnitOfMeasure
from .serializers import ProductSerializer, ProductWriteSerializer, ReferenceSerializer

LIST = [OpenApiParameter(p, str) for p in ("q", "kind", "category", "entity", "state")]


class ProductViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = ProductSerializer
    pagination_class = OmniPagination

    def get_queryset(self):
        qs = selectors.visible_products(self.request.user)
        return selectors.filter_products(qs, self.request.query_params) if self.action == "list" else qs

    @extend_schema(parameters=LIST)
    def list(self, request, *args, **kwargs):
        """A07 — search the catalogue (active by default; state=archived|all)."""
        return super().list(request, *args, **kwargs)

    def _out(self, product, code=status.HTTP_200_OK):
        return Response(ProductSerializer(product, context=self.get_serializer_context()).data, status=code)

    @extend_schema(request=ProductWriteSerializer, responses={201: ProductSerializer})
    def create(self, request):
        """A01."""
        s = ProductWriteSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        data = dict(s.validated_data)
        entity_id = data.pop("entity_id", None)
        if entity_id is None or not accessible_entities(request.user).filter(pk=entity_id).exists():
            raise NotFound()
        return self._out(services.create_product(actor=request.user, entity_id=entity_id,
                                                 name=data.pop("name", ""), **data), status.HTTP_201_CREATED)

    @extend_schema(request=ProductWriteSerializer, responses=ProductSerializer)
    def partial_update(self, request, pk=None):
        """A02, A03."""
        s = ProductWriteSerializer(data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        data = dict(s.validated_data)
        data.pop("entity_id", None)
        return self._out(services.update_product(actor=request.user, product=self.get_object(), **data))

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def archive(self, request, pk=None):
        """A04."""
        return self._out(services.archive_product(actor=request.user, product=self.get_object()))

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def restore(self, request, pk=None):
        """A05."""
        return self._out(services.restore_product(actor=request.user, product=self.get_object()))

    @extend_schema(responses=HistorySerializer(many=True))
    @action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        return Response(HistorySerializer(history(self.get_object()), many=True).data)


def _reference_viewset(model, label: str):
    class ReferenceViewSet(viewsets.ViewSet):
        @extend_schema(parameters=[OpenApiParameter("entity", int, required=True)])
        def list(self, request):
            entity_id = int(request.query_params.get("entity") or 0)
            if not accessible_entities(request.user).filter(pk=entity_id).exists():
                raise NotFound()
            if not has_perm(request.user, perms.VIEW, entity_id=entity_id):
                return Response([])
            rows = model.objects.filter(entity_id=entity_id)
            return Response([{"id": r.pk, "code": r.code, "label": r.label(), "labels": r.labels,
                              "is_active": r.is_active, "in_use": r.in_use()} for r in rows])

        def _save(self, request, item_id=None):
            s = ReferenceSerializer(data=request.data)
            s.is_valid(raise_exception=True)
            item = services.save_reference(actor=request.user, model=model, item_id=item_id, **s.validated_data)
            return Response({"id": item.pk, "code": item.code, "label": item.label(), "is_active": item.is_active})

        @extend_schema(request=ReferenceSerializer)
        def create(self, request):
            return self._save(request)

        @extend_schema(request=ReferenceSerializer)
        def partial_update(self, request, pk=None):
            get_object_or_404(model, pk=pk, entity__in=accessible_entities(request.user))
            return self._save(request, item_id=int(pk))

    ReferenceViewSet.__name__ = f"{label}ViewSet"
    return ReferenceViewSet


UnitViewSet = _reference_viewset(UnitOfMeasure, "Unit")
CategoryViewSet = _reference_viewset(ProductCategory, "Category")
