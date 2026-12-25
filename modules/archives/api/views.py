"""Thin views: validate input, call a service or selector, serialize. No business rules here."""
from __future__ import annotations

from django.db import transaction
from django.db.models import Count
from django.http import Http404, HttpResponse, StreamingHttpResponse
from django.shortcuts import get_object_or_404
from django.utils.http import content_disposition_header
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from omni.core.audit import history
from omni.core.permissions import PermissionDenied, accessible_entities, filter_queryset, has_perm
from omni.core.serializers import HistorySerializer

from .. import permissions as perms
from .. import selectors, storage
from ..disposal import due_for_destruction, render_disposal_list
from ..models import FilingNode, RetentionRule, StorageConfig
from ..services import archive as svc
from .serializers import (
    DestroySerializer,
    DocumentFileSerializer,
    DocumentSerializer,
    DocumentUpdateSerializer,
    FilingNodeSerializer,
    FilingNodeWriteSerializer,
    RetentionRuleSerializer,
    RetentionRuleWriteSerializer,
    StorageSaveSerializer,
    VersionUploadSerializer,
)


class RetentionRuleViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """Retention schedule of an entity, apart from the filing plan (period, final action, legal reference)."""
    serializer_class = RetentionRuleSerializer
    pagination_class = None

    def get_queryset(self):
        qs = filter_queryset(RetentionRule.objects.all(), self.request.user, perms.VIEW)
        if entity := self.request.query_params.get("entity"):
            qs = qs.filter(entity_id=entity)
        if self.request.query_params.get("active") == "true":
            qs = qs.filter(is_active=True)
        return qs.annotate(nodes_count=Count("nodes")).order_by("code")

    @extend_schema(request=RetentionRuleWriteSerializer, responses={201: RetentionRuleSerializer})
    def create(self, request):
        s = RetentionRuleWriteSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        rule = svc.save_rule(actor=request.user, entity_id=int(request.data.get("entity_id") or 0),
                             **s.validated_data)
        return Response(RetentionRuleSerializer(rule).data, status=status.HTTP_201_CREATED)

    @extend_schema(request=RetentionRuleWriteSerializer, responses=RetentionRuleSerializer)
    def partial_update(self, request, pk=None):
        rule = get_object_or_404(self.get_queryset(), pk=pk)
        s = RetentionRuleWriteSerializer(data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        rule = svc.save_rule(actor=request.user, entity_id=rule.entity_id, rule=rule, **s.validated_data)
        return Response(RetentionRuleSerializer(rule).data)


class FilingNodeViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """A01 — Filing plan of an entity (headings with retention rules), and A02 checklist."""
    serializer_class = FilingNodeSerializer
    pagination_class = None

    def get_queryset(self):
        qs = filter_queryset(FilingNode.objects.all(), self.request.user, perms.VIEW)
        if entity := self.request.query_params.get("entity"):
            qs = qs.filter(entity_id=entity)
        if self.request.query_params.get("active") == "true":
            qs = qs.filter(is_active=True)
        return (qs.select_related("retention_rule", "parent__retention_rule", "parent__parent__retention_rule")
                .annotate(documents_count=Count("documents")).order_by("code"))

    @extend_schema(request=FilingNodeWriteSerializer, responses={201: FilingNodeSerializer})
    def create(self, request):
        s = FilingNodeWriteSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        entity = int(request.data.get("entity_id") or 0)
        node = svc.save_node(actor=request.user, entity_id=entity, **s.validated_data)
        return Response(FilingNodeSerializer(node).data, status=status.HTTP_201_CREATED)

    @extend_schema(request=FilingNodeWriteSerializer, responses=FilingNodeSerializer)
    def partial_update(self, request, pk=None):
        node = get_object_or_404(self.get_queryset(), pk=pk)
        s = FilingNodeWriteSerializer(data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        node = svc.save_node(actor=request.user, entity_id=node.entity_id, node=node, **s.validated_data)
        return Response(FilingNodeSerializer(node).data)

    @extend_schema(parameters=[OpenApiParameter("entity", int)])
    @action(detail=False, methods=["get"])
    def checklist(self, request):
        """A02 — Configuration checklist; add-ons requiring "archives configured" read it."""
        entity = request.query_params.get("entity")
        if not entity or not accessible_entities(request.user).filter(pk=entity).exists():
            return Response({"detail": "entity"}, status=status.HTTP_404_NOT_FOUND)
        return Response(selectors.checklist(int(entity)).as_dict())


    @extend_schema(parameters=[OpenApiParameter("entity", int)])
    @action(detail=False, methods=["get"])
    def permissions(self, request):
        """What the user may do in the archives of the entity (to show the right forms)."""
        entity = int(request.query_params.get("entity") or 0)
        return Response({"manage_plan": has_perm(request.user, perms.MANAGE_PLAN, entity_id=entity),
                         "add_document": has_perm(request.user, perms.ADD, entity_id=entity),
                         "manage_storage": has_perm(request.user, perms.MANAGE_STORAGE, entity_id=entity),
                         "dispose": has_perm(request.user, perms.DISPOSE, entity_id=entity)})


class DocumentViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Documents (module 14). One POST action per transition of docs/05-etats.md; no delete."""
    serializer_class = DocumentSerializer
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_queryset(self):
        qs = selectors.visible_documents(self.request.user)
        return selectors.filter_documents(qs, self.request.query_params) if self.action == "list" else qs

    def _detail(self, document, code=status.HTTP_200_OK) -> Response:
        document = self.get_queryset().filter(pk=document.pk).first() or document
        return Response(DocumentSerializer(document, context=self.get_serializer_context()).data, status=code)

    @extend_schema(parameters=[OpenApiParameter(p, str) for p in
                               ("entity", "node_id", "status", "due", "q", "source_type", "source_id", "ordering")])
    def list(self, request, *args, **kwargs):
        """A07 — Search; `due=true`: A08 documents eligible for the final action."""
        return super().list(request, *args, **kwargs)

    @extend_schema(request={"multipart/form-data": DocumentFileSerializer}, responses={201: DocumentSerializer})
    def create(self, request):
        """A03 — File a document (multipart: file + record)."""
        s = DocumentFileSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        data = s.validated_data
        upload = data.pop("file", None)
        extra = {k: data.pop(k) for k in ("folder_id", "type_id", "metadata")}
        if not data.get("node_id"):
            from ..models import Folder
            folder = Folder.objects.filter(pk=extra["folder_id"], entity_id=data["entity_id"]).first()
            if folder is None:
                return Response({"node_id": ["Choose a heading or a folder."]}, status=status.HTTP_400_BAD_REQUEST)
            data["node_id"] = folder.node_id
        with transaction.atomic():
            document = svc.file_document(actor=request.user, upload=upload, **data)
            if any(v is not None for v in extra.values()):
                from ..services.metadata import describe_document
                describe_document(actor=request.user, document=document, **extra)
        return self._detail(document, status.HTTP_201_CREATED)

    @extend_schema(request=DocumentUpdateSerializer, responses=DocumentSerializer)
    def partial_update(self, request, pk=None):
        """A05 — Edit the record."""
        document = self.get_object()
        s = DocumentUpdateSerializer(data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        extra = set(request.data) - set(DocumentUpdateSerializer().fields)
        changes = {**s.validated_data, **{k: request.data[k] for k in extra}}
        return self._detail(svc.update_document(document=document, actor=request.user, changes=changes))

    @extend_schema(request={"multipart/form-data": VersionUploadSerializer}, responses={201: DocumentSerializer})
    @action(detail=True, methods=["post"])
    def versions(self, request, pk=None):
        """A04 — Add a version."""
        s = VersionUploadSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        document = self.get_object()
        svc.add_version(document=document, actor=request.user, upload=s.validated_data.get("file"))
        return self._detail(document, status.HTTP_201_CREATED)

    @extend_schema(request=None, responses=DocumentSerializer)
    @action(detail=True, methods=["post"])
    def close(self, request, pk=None):
        """A06 — Close (retention starts)."""
        return self._detail(svc.close_document(document=self.get_object(), actor=request.user))

    @extend_schema(request=DestroySerializer, responses=DocumentSerializer)
    @action(detail=True, methods=["post"])
    def destroy_files(self, request, pk=None):
        """A09 — Destroy (files erased, record kept)."""
        s = DestroySerializer(data=request.data)
        s.is_valid(raise_exception=True)
        return self._detail(svc.destroy_document(document=self.get_object(), actor=request.user,
                                                 reason=s.validated_data["reason"]))

    @extend_schema(request=None, responses=DocumentSerializer)
    @action(detail=True, methods=["post"])
    def keep(self, request, pk=None):
        """A10 — Keep permanently."""
        return self._detail(svc.keep_document(document=self.get_object(), actor=request.user))

    @extend_schema(parameters=[OpenApiParameter("version", int)], responses={(200, "application/octet-stream"): bytes})
    @action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        """A07 — Download a version (latest by default). Rights checked, access journaled."""
        document = self.get_object()
        if "download" not in selectors.allowed_actions(request.user, document):
            raise PermissionDenied(perms.VIEW_CONFIDENTIAL)
        number = request.query_params.get("version")
        versions = document.versions.all()
        version = versions.filter(number=number).first() if number else versions.first()
        if version is None or not version.available:
            raise Http404
        try:
            chunks = storage.for_version(version).open(version.storage_ref)
            first = next(chunks, b"")  # fail before sending headers if the provider is unreachable
        except storage.StorageError as e:
            return Response({"message": str(e)}, status=status.HTTP_502_BAD_GATEWAY)
        svc.log_download(document=document, version=version, actor=request.user)

        def stream():
            yield first
            yield from chunks
        response = StreamingHttpResponse(stream(), content_type=version.mime_type)
        response["Content-Disposition"] = content_disposition_header(True, version.filename)
        response["Content-Length"] = str(version.size)
        response["X-Content-Type-Options"] = "nosniff"
        return response

    @extend_schema(parameters=[OpenApiParameter("entity", int)], responses={(200, "application/pdf"): bytes})
    @action(detail=False, methods=["get"], url_path="disposal-list")
    def disposal_list(self, request):
        """A08 — Disposal list (PDF) of the documents whose destruction is due, to be signed."""
        entity = accessible_entities(request.user).filter(pk=request.query_params.get("entity") or 0).first()
        if entity is None:
            raise Http404
        if not has_perm(request.user, perms.DISPOSE, entity_id=entity.pk):
            raise PermissionDenied(perms.DISPOSE)
        reference, content = render_disposal_list(entity, due_for_destruction(entity.pk))
        response = HttpResponse(content, content_type="application/pdf")
        response["Content-Disposition"] = content_disposition_header(True, f"{reference}.pdf")
        return response

    @extend_schema(responses=HistorySerializer(many=True))
    @action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        """A07 — Journal of the document (includes every download)."""
        document = get_object_or_404(selectors.visible_documents(request.user), pk=pk)
        return Response(HistorySerializer(history(document), many=True).data)


def _config_dict(config: StorageConfig) -> dict:
    """Never returns a secret: only which secret fields are set."""
    return {"provider": config.provider, "options": config.options, "secrets_set": sorted(config.secrets),
            "is_active": config.is_active, "last_check_ok": config.last_check_ok, "last_error": config.last_error,
            "last_check_at": config.last_check_at}


class StorageViewSet(viewsets.ViewSet):
    """Storage providers of an entity (extension point `storage_providers`)."""

    def _entity(self, request, entity_id) -> int:
        if not accessible_entities(request.user).filter(pk=entity_id or 0).exists():
            raise Http404
        if not has_perm(request.user, perms.MANAGE_STORAGE, entity_id=int(entity_id)):
            raise PermissionDenied(perms.MANAGE_STORAGE)
        return int(entity_id)

    @extend_schema(parameters=[OpenApiParameter("entity", int)])
    def list(self, request):
        """Installed providers (with their fields) and the entity's configurations."""
        entity = self._entity(request, request.query_params.get("entity"))
        providers = [{"name": cls.name, "label": cls.label,
                      "fields": [{"name": f.name, "secret": f.secret, "required": f.required, "kind": f.kind,
                                  "default": f.default} for f in cls.fields]}
                     for cls in storage.REGISTRY.values()]
        configs = [_config_dict(c) for c in StorageConfig.objects.filter(entity_id=entity).order_by("provider")]
        active = next((c["provider"] for c in configs if c["is_active"]), storage.LocalProvider.name)
        return Response({"providers": providers, "configs": configs, "active": active})

    @extend_schema(request=StorageSaveSerializer)
    def create(self, request):
        """Save a provider's settings, test the connection, and activate it if the test passes."""
        s = StorageSaveSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        entity = self._entity(request, s.validated_data["entity_id"])
        config = svc.save_storage_config(actor=request.user, entity_id=entity, provider=s.validated_data["provider"],
                                         options=s.validated_data["options"], secrets=s.validated_data["secrets"])
        return Response(_config_dict(config), status=status.HTTP_201_CREATED)

    @extend_schema(parameters=[OpenApiParameter("entity", int)], request=None)
    @action(detail=False, methods=["post"])
    def test(self, request):
        """Re-test the active provider."""
        entity = self._entity(request, request.query_params.get("entity"))
        config = svc.test_storage(actor=request.user, entity_id=entity)
        if config is None:
            ok = selectors.checklist(entity).storage_space
            return Response({"provider": storage.LocalProvider.name, "last_check_ok": ok, "last_error": ""})
        return Response(_config_dict(config))

    @extend_schema(parameters=[OpenApiParameter("entity", int)], request=None)
    @action(detail=False, methods=["post"], url_path="use-local")
    def use_local(self, request):
        """New files go back to the local disk (older files stay where they are)."""
        entity = self._entity(request, request.query_params.get("entity"))
        svc.use_local_storage(actor=request.user, entity_id=entity)
        return Response({"active": storage.LocalProvider.name})
