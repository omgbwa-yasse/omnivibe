"""API of the add-on documents_sign_qualified."""
from __future__ import annotations

from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.urls import path
from rest_framework.response import Response

from addons.connectors.urls import entity_of, guard
from addons.documents_sign import services as sign

from . import services as s
from .models import QualifiedEnvelope


@guard(["GET"])
def detail(request, pk):
    return Response(s.detail(request.user, pk))


@guard(["POST"])
def send(request, pk):
    s.send_qualified(request.user, sign.get(request.user, pk))
    return Response(s.detail(request.user, pk))


@guard(["POST"])
def refresh(request, pk):
    sign.get(request.user, pk)
    s.refresh(get_object_or_404(QualifiedEnvelope, request_id=pk))
    return Response(s.detail(request.user, pk))


@guard(["POST"])
def demo(request, pk):
    sign.get(request.user, pk)
    e = get_object_or_404(QualifiedEnvelope, request_id=pk)
    s.demo_answer(request.user, e, str(request.data.get("answer")) == "ok")
    return Response(s.detail(request.user, pk))


@guard(["GET"])
def signed_pdf(request, pk):
    sign.get(request.user, pk)
    e = get_object_or_404(QualifiedEnvelope, request_id=pk, status="signed")
    with e.signed_pdf.open("rb") as f:
        r = HttpResponse(f.read(), content_type="application/pdf")
    r["Content-Disposition"] = f'attachment; filename="signe-qualifie-{e.ref}.pdf"'
    return r


@guard(["POST"])
def stamp_file(request):
    """Timestamp any file (its hash only leaves the server)."""
    from omni.core.permissions import ensure_perm
    entity = entity_of(request)
    ensure_perm(request.user, "documents_sign.add_signaturerequest", entity_id=entity)
    f = request.FILES.get("file")
    if f is None or f.size > 50 * 1024 * 1024:
        from django.core.exceptions import ValidationError
        raise ValidationError({"file": "Fichier manquant ou trop gros (50 Mo au plus)."})
    t = s.timestamp(f.read(), entity_id=entity)
    r = HttpResponse(bytes(t.token), content_type="application/timestamp-reply")
    r["Content-Disposition"] = f'attachment; filename="{f.name}.tsr"'
    return r


urlpatterns = [
    path("documents_sign_qualified/requests/<uuid:pk>", detail),
    path("documents_sign_qualified/requests/<uuid:pk>/send", send),
    path("documents_sign_qualified/requests/<uuid:pk>/refresh", refresh),
    path("documents_sign_qualified/requests/<uuid:pk>/demo", demo),
    path("documents_sign_qualified/requests/<uuid:pk>/signed.pdf", signed_pdf),
    path("documents_sign_qualified/timestamp", stamp_file),
]
