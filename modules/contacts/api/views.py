"""Thin views: validate input, call a service or selector, serialize. No business rules here."""
from __future__ import annotations

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from omni.core.audit import history
from omni.core.serializers import HistorySerializer

from .. import selectors
from ..services import contact as svc
from .serializers import (
    ContactCreateSerializer,
    ContactDetailSerializer,
    ContactSerializer,
    ContactUpdateSerializer,
    MergeSerializer,
)

LIST_PARAMS = [OpenApiParameter(p, str, description=d) for p, d in [
    ("entity", "Entity id"), ("state", "active (default) | archived | all"), ("kind", "person | company"),
    ("q", "Search in name, email, phone, city"), ("tag", "Tag"), ("company_id", "Organization id"),
    ("ordering", "name, created_at, city (prefix - for descending)"),
]]


class ContactViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Contacts (module 9). One POST action per transition of docs/05-etats.md; no delete."""
    serializer_class = ContactSerializer

    def get_queryset(self):
        qs = selectors.visible_contacts(self.request.user)
        return selectors.filter_contacts(qs, self.request.query_params) if self.action == "list" else qs

    def _detail(self, contact, code=status.HTTP_200_OK) -> Response:
        contact = selectors.visible_contacts(self.request.user).filter(pk=contact.pk).first() or contact
        contact.allowed_actions = selectors.allowed_actions(self.request.user, contact)
        return Response(ContactDetailSerializer(contact, context=self.get_serializer_context()).data, status=code)

    @extend_schema(parameters=LIST_PARAMS)
    def list(self, request, *args, **kwargs):
        """A07 — Search and filter."""
        return super().list(request, *args, **kwargs)

    @extend_schema(responses=ContactDetailSerializer)
    def retrieve(self, request, *args, **kwargs):
        """A08 — Contact record with the actions the user can do now."""
        return self._detail(self.get_object())

    @extend_schema(request=ContactCreateSerializer, responses={201: ContactDetailSerializer})
    def create(self, request):
        """A01 — Create. 422 with `errors.duplicate_of` (ids) while a possible duplicate is not confirmed."""
        s = ContactCreateSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        return self._detail(svc.create_contact(actor=request.user, **s.validated_data), status.HTTP_201_CREATED)

    @extend_schema(request=ContactUpdateSerializer, responses=ContactDetailSerializer)
    def partial_update(self, request, pk=None):
        """A03 — Edit. Unknown or locked fields (kind, entity…) are refused (422)."""
        contact = self.get_object()
        s = ContactUpdateSerializer(data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        extra = set(request.data) - set(ContactUpdateSerializer().fields)
        changes = {**s.validated_data, **{k: request.data[k] for k in extra}}
        return self._detail(svc.update_contact(contact=contact, actor=request.user, changes=changes))

    @extend_schema(request=None, responses=ContactDetailSerializer)
    @action(detail=True, methods=["post"])
    def archive(self, request, pk=None):
        """A04 — Archive."""
        return self._detail(svc.archive_contact(contact=self.get_object(), actor=request.user))

    @extend_schema(request=None, responses=ContactDetailSerializer)
    @action(detail=True, methods=["post"])
    def restore(self, request, pk=None):
        """A05 — Restore."""
        return self._detail(svc.restore_contact(contact=self.get_object(), actor=request.user))

    @extend_schema(request=MergeSerializer, responses=ContactDetailSerializer)
    @action(detail=True, methods=["post"])
    def merge(self, request, pk=None):
        """A06 — Merge `absorbed_id` into this contact."""
        s = MergeSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        absorbed = get_object_or_404(selectors.visible_contacts(request.user), pk=s.validated_data["absorbed_id"])
        return self._detail(svc.merge_contacts(keep=self.get_object(), absorbed=absorbed, actor=request.user))

    @extend_schema(parameters=[OpenApiParameter(p, str) for p in ("entity", "name", "email", "phone", "exclude")],
                   responses=ContactSerializer(many=True))
    @action(detail=False, methods=["get"])
    def duplicates(self, request):
        """A02 — Possible duplicates of the values being typed (same entity, active contacts)."""
        p = request.query_params
        visible = set(selectors.visible_contacts(request.user).values_list("pk", flat=True))
        found = [c for c in selectors.find_duplicates(
            entity_id=int(p.get("entity") or 0), name=p.get("name", ""), email=p.get("email", ""),
            phone=p.get("phone", ""), exclude_id=p.get("exclude") or None) if c.pk in visible]
        return Response(ContactSerializer(found, many=True, context=self.get_serializer_context()).data)

    @extend_schema(responses=HistorySerializer(many=True))
    @action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        """A08 — Journal of the contact (module 6)."""
        contact = get_object_or_404(selectors.visible_contacts(request.user), pk=pk)
        return Response(HistorySerializer(history(contact), many=True).data)
