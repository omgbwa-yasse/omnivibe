"""API of the add-on freight_customs_edi."""
from __future__ import annotations

from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.urls import path
from rest_framework.response import Response

from addons.connectors.urls import entity_of, guard
from omni.core.permissions import ensure_perm

from . import services as s
from .models import CustomsSubmission


@guard(["GET"])
def overview(request):
    return Response(s.overview(request.user, entity_of(request)))


@guard(["POST"])
def send(request, pk):
    s.send(request.user, s.get_decl(request.user, pk))
    return Response({"ok": True})


@guard(["POST"])
def refresh(request, pk):
    d = s.get_decl(request.user, pk)
    sub = s.refresh(get_object_or_404(CustomsSubmission, declaration=d), actor=request.user)
    return Response({"status": sub.status})


@guard(["GET"])
def message(request, pk):
    d = s.get_decl(request.user, pk)
    sub = CustomsSubmission.objects.filter(declaration=d).first()
    if sub is None:
        ensure_perm(request.user, "freight_forwarding.change_declaration", entity_id=d.entity_id)
    xml = sub.message if sub else s.message(d)
    r = HttpResponse(xml, content_type="application/xml; charset=utf-8")
    r["Content-Disposition"] = f'attachment; filename="declaration-{d.shipment.number}.xml"'
    return r


urlpatterns = [
    path("freight_customs_edi/declarations", overview),
    path("freight_customs_edi/declarations/<int:pk>/send", send),
    path("freight_customs_edi/declarations/<int:pk>/refresh", refresh),
    path("freight_customs_edi/declarations/<int:pk>/message.xml", message),
]
