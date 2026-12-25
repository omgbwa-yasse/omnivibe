"""API of the metadata referentials (menu « Métadonnées ») and of the folders of module 14."""
from __future__ import annotations

from django.db.models import Count
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response

from omni.core.permissions import PermissionDenied, accessible_entities, filter_queryset, has_perm

from .. import permissions as perms
from .. import selectors
from ..models import Document, Folder, MetadataField, RecordType, ValueDomain
from ..services import metadata as svc


def _seeded(eid: int) -> int:
    if not RecordType.objects.filter(entity_id=eid).exists():
        from ..metadata_defaults import ensure_defaults
        ensure_defaults(eid)
    return eid


def _entity(request) -> int:
    raw = request.query_params.get("entity") or request.data.get("entity") or request.data.get("entity_id")
    allowed = list(accessible_entities(request.user).values_list("pk", flat=True))
    eid = int(raw) if raw else (allowed[0] if allowed else 0)
    if eid not in allowed or not has_perm(request.user, perms.VIEW, entity_id=eid):
        raise PermissionDenied(perms.VIEW)
    return eid


def _domain(d: ValueDomain) -> dict:
    return {"id": d.pk, "code": d.code, "name": d.name, "description": d.description, "is_active": d.is_active,
            "is_system": d.is_system, "types_count": d.types.count(),
            "values": [{"id": v.pk, "code": v.code, "label": v.label, "description": v.description,
                        "is_active": v.is_active}
                       for v in d.values.all()]}


def _field(f: MetadataField) -> dict:
    return {"id": f.pk, "code": f.code, "name": f.name, "description": f.description, "data_type": f.data_type,
            "data_type_label": f.get_data_type_display(), "domain_id": f.domain_id,
            "domain_name": f.domain.name if f.domain else None, "max_length": f.max_length,
            "searchable": f.searchable, "is_active": f.is_active, "is_system": f.is_system,
            "types_count": f.profiles.count()}


def _type(t: RecordType) -> dict:
    return {"id": t.pk, "kind": t.kind, "code": t.code, "name": t.name, "description": t.description,
            "code_prefix": t.code_prefix, "default_node_id": t.default_node_id, "is_active": t.is_active,
            "document_type_ids": [d.pk for d in t.document_types.all()],
            "profile": [{"field_id": p.field_id, "field_name": p.field.name, "data_type": p.field.data_type,
                         "mandatory": p.mandatory, "visible": p.visible, "readonly": p.readonly,
                         "default_value": p.default_value, "group": p.group}
                        for p in t.profile.select_related("field")],
            "domain_id": t.domain_id, "is_system": t.is_system}


def _payload(request, keys) -> dict:
    return {k: request.data[k] for k in keys if k in request.data}


@api_view(["GET", "POST"])
def domains(request):
    eid = _seeded(_entity(request))
    if request.method == "POST":
        d = svc.save_domain(actor=request.user, entity_id=eid,
                            **_payload(request, ("name", "code", "description", "is_active", "values")))
        return Response(_domain(d), status=201)
    return Response({"data": [_domain(d) for d in ValueDomain.objects.filter(entity_id=eid)
                              .prefetch_related("values")]})


@api_view(["PATCH"])
def domain_detail(request, pk: int):
    d = get_object_or_404(ValueDomain, pk=pk, entity__in=accessible_entities(request.user))
    data = {"name": d.name, **_payload(request, ("name", "description", "is_active", "values"))}
    return Response(_domain(svc.save_domain(actor=request.user, entity_id=d.entity_id, domain=d, **data)))


FIELD_KEYS = ("name", "code", "description", "data_type", "domain_id", "max_length", "searchable", "is_active")


@api_view(["GET", "POST"])
def fields(request):
    eid = _seeded(_entity(request))
    if request.method == "POST":
        f = svc.save_field(actor=request.user, entity_id=eid, **_payload(request, FIELD_KEYS))
        return Response(_field(f), status=201)
    return Response({"data": [_field(f) for f in MetadataField.objects.filter(entity_id=eid).select_related("domain")],
                     "data_types": [{"value": v, "label": str(lbl)} for v, lbl in MetadataField.DataType.choices]})


@api_view(["PATCH"])
def field_detail(request, pk: int):
    f = get_object_or_404(MetadataField, pk=pk, entity__in=accessible_entities(request.user))
    return Response(_field(svc.save_field(actor=request.user, entity_id=f.entity_id, field=f,
                                          **_payload(request, FIELD_KEYS))))


TYPE_KEYS = ("kind", "name", "code", "description", "code_prefix", "default_node_id", "order", "is_active",
             "profile", "document_type_ids")


@api_view(["GET", "POST"])
def types(request):
    eid = _seeded(_entity(request))
    if request.method == "POST":
        t = svc.save_type(actor=request.user, entity_id=eid, **_payload(request, TYPE_KEYS))
        return Response(_type(t), status=201)
    qs = RecordType.objects.filter(entity_id=eid).prefetch_related("document_types")
    if kind := request.query_params.get("kind"):
        qs = qs.filter(kind=kind)
    return Response({"data": [_type(t) for t in qs]})


@api_view(["GET", "PATCH"])
def type_detail(request, pk: int):
    t = get_object_or_404(RecordType, pk=pk, entity__in=accessible_entities(request.user))
    if request.method == "PATCH":
        data = {k: v for k, v in _payload(request, TYPE_KEYS).items() if k != "kind"}
        t = svc.save_type(actor=request.user, entity_id=t.entity_id, record_type=t, **data)
    return Response(_type(t))


@api_view(["GET"])
def form(request, pk: int):
    """The fields of a type's profile, for a form (with the values of the list fields)."""
    t = get_object_or_404(RecordType, pk=pk, entity__in=accessible_entities(request.user))
    return Response({"data": svc.form_fields(t)})


def _folder(f: Folder, *, full: bool = False, user=None) -> dict:
    row = {"id": str(f.pk), "reference": f.reference, "title": f.title, "status": f.status,
           "type_id": f.folder_type_id, "type_name": f.folder_type.name if f.folder_type else None,
           "node_id": f.node_id, "node_label": f"{f.node.code} {f.node.title}",
           "parent_id": str(f.parent_id or "") or None,
           "producer_id": f.producer_id, "producer_name": f.producer.name if f.producer_id else None,
           "documents_count": getattr(f, "n_docs", None), "metadata": f.metadata,
           "created_at": f.created_at.isoformat(), "entity_id": f.entity_id}
    if full:
        row["fields"] = svc.form_fields(f.folder_type, f.metadata)
        docs = selectors.visible_documents(user).filter(folder=f)
        row["documents"] = [{"id": str(d.pk), "title": d.title, "status": d.status,
                             "type_name": d.doc_type.name if d.doc_type else None,
                             "mime": d.versions.all()[0].mime_type if d.versions.all() else None,
                             "created_at": d.created_at.isoformat()} for d in docs.select_related("doc_type")]
        row["children"] = [_folder(c) for c in f.children.select_related("folder_type", "node")]
        row["accepted_type_ids"] = [t.pk for t in f.folder_type.document_types.all()] if f.folder_type else []
    return row


def _folders(user):
    return filter_queryset(Folder.objects.select_related("folder_type", "node", "producer"), user, perms.VIEW)


FOLDER_KEYS = ("title", "type_id", "node_id", "parent_id", "metadata", "status", "producer_id")


@api_view(["GET", "POST"])
def folders(request):
    eid = _seeded(_entity(request))
    if request.method == "POST":
        f = svc.save_folder(actor=request.user, entity_id=eid, **_payload(request, FOLDER_KEYS))
        return Response(_folder(f, full=True, user=request.user), status=201)
    qs = _folders(request.user).filter(entity_id=eid).annotate(n_docs=Count("documents"))
    p = request.query_params
    if p.get("node_id"):
        qs = qs.filter(node_id=p["node_id"])
    if p.get("type_id"):
        qs = qs.filter(folder_type_id=p["type_id"])
    if p.get("parent_id"):
        qs = qs.filter(parent_id=p["parent_id"])
    if p.get("in_node"):  # tree view: top folders of the heading
        qs = qs.filter(node_id=p["in_node"], parent__isnull=True)
    if p.get("producer_id"):
        qs = qs.filter(producer_id=p["producer_id"])
    if q := (p.get("q") or "").strip():
        qs = qs.filter(title__icontains=q) | qs.filter(reference__icontains=q)
    return Response({"data": [_folder(f) for f in qs[:500]]})


@api_view(["GET", "PATCH"])
def folder_detail(request, pk):
    f = get_object_or_404(_folders(request.user), pk=pk)
    if request.method == "PATCH":
        f = svc.save_folder(actor=request.user, entity_id=f.entity_id, folder=f,
                            **_payload(request, ("title", "node_id", "parent_id", "metadata", "status",
                                                 "producer_id")))
    return Response(_folder(f, full=True, user=request.user))


@api_view(["POST"])
def describe(request, pk):
    """Attach a document to a folder (or detach it), set its type and its metadata."""
    d = get_object_or_404(selectors.visible_documents(request.user), pk=pk)
    data = _payload(request, ("folder_id", "type_id", "metadata", "detach"))
    doc: Document = svc.describe_document(actor=request.user, document=d, **data)
    return Response({"id": str(doc.pk), "folder_id": str(doc.folder_id or "") or None, "type_id": doc.doc_type_id,
                     "metadata": doc.metadata, "fields": svc.form_fields(doc.doc_type, doc.metadata)})


@api_view(["GET"])
def producers(request):
    """Units of the entity that can produce archives (filter and form), with the default one for the user."""
    from omni.core.models import Unit
    eid = _entity(request)
    rows = Unit.objects.filter(entity_id=eid).order_by("name").values("id", "name", "code")
    fields = {f.name for f in Unit._meta.get_fields()}
    if "is_active" in fields:
        rows = rows.filter(is_active=True)
    elif "archived_at" in fields:
        rows = rows.filter(archived_at__isnull=True)
    return Response({"data": list(rows), "default_id": selectors.actor_unit_id(request.user, eid)})
