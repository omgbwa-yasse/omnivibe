"""API of the add-on: mail types (→ circuit), and the circuit of one mail.

    GET  correspondence/circuits?entity=          mail types and their circuit
    POST correspondence/circuits                   {entity_id, code, name, direction, workflow_id, close_mail_when_done}
    PATCH correspondence/circuits/<id>
    GET  correspondence/workflows?entity=          published circuits of module 16 (to choose from)
    GET  correspondence/mails/<uuid>/circuit       progress of the mail's circuit, and the types it may follow
    POST correspondence/mails/<uuid>/circuit       {circuit_id}: start
"""
from __future__ import annotations

import json

from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from modules.correspondence import selectors
from modules.workflows.models import WorkflowDefinition
from omni.api import _auth
from omni.core.permissions import PermissionDenied, accessible_entities

from . import services as svc
from .models import MailCircuit


def _body(request) -> dict:
    try:
        data = json.loads(request.body or "{}")
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _row(c: MailCircuit) -> dict:
    return {"id": c.id, "entity_id": c.entity_id, "code": c.code, "name": c.name, "direction": c.direction,
            "workflow_id": c.workflow_id, "workflow": c.workflow.name, "close_mail_when_done": c.close_mail_when_done,
            "is_active": c.is_active, "steps": c.workflow.steps.count()}


def _errors(e: ValidationError | PermissionDenied) -> JsonResponse:
    if isinstance(e, PermissionDenied):
        return JsonResponse({"message": str(e)}, status=403)
    return JsonResponse({"message": "; ".join(m for v in e.message_dict.values() for m in v),
                         "errors": e.message_dict}, status=422)


FIELDS = ("code", "name", "direction", "workflow_id", "close_mail_when_done", "is_active")


@csrf_exempt
def circuits(request, pk: int | None = None):
    if denied := _auth(request):
        return denied
    visible = MailCircuit.objects.filter(entity__in=accessible_entities(request.user)).select_related("workflow")
    try:
        if pk is not None:
            c = visible.filter(pk=pk).first()
            if c is None:
                return JsonResponse({"message": "Not found"}, status=404)
            if request.method != "PATCH":
                return JsonResponse(_row(c))
            body = _body(request)
            c = svc.save_circuit(actor=request.user, entity_id=c.entity_id, circuit=c,
                                 **{k: v for k, v in body.items() if k in FIELDS})
            return JsonResponse(_row(c))
        if request.method == "POST":
            body = _body(request)
            c = svc.save_circuit(actor=request.user, entity_id=int(body.get("entity_id") or 0),
                                 **{k: v for k, v in body.items() if k in FIELDS})
            return JsonResponse(_row(c), status=201)
    except (ValidationError, PermissionDenied) as e:
        return _errors(e)
    rows = visible.filter(entity_id=request.GET.get("entity") or 0)
    return JsonResponse({"data": [_row(c) for c in rows]})


@csrf_exempt
def workflows(request):
    if denied := _auth(request):
        return denied
    eid = request.GET.get("entity") or 0
    if not accessible_entities(request.user).filter(pk=eid).exists():
        return JsonResponse({"data": []})
    rows = WorkflowDefinition.objects.filter(entity_id=eid, status="published").order_by("name")
    return JsonResponse({"data": [{"id": d.id, "name": d.name, "steps": d.steps.count(), "sla_days": d.sla_days}
                                  for d in rows]})


@csrf_exempt
def mail_circuit(request, pk):
    if denied := _auth(request):
        return denied
    mail = selectors.visible_mails(request.user).filter(pk=pk).first()
    if mail is None:
        return JsonResponse({"message": "Not found"}, status=404)
    if request.method == "POST":
        circuit = MailCircuit.objects.filter(pk=_body(request).get("circuit_id") or 0,
                                             entity_id=mail.entity_id).select_related("workflow").first()
        if circuit is None:
            return JsonResponse({"message": "Choose a mail type.", "errors": {"circuit_id": ["Required."]}},
                                status=422)
        try:
            svc.start(mail=mail, circuit=circuit, actor=request.user)
        except (ValidationError, PermissionDenied) as e:
            return _errors(e)
    return JsonResponse({"progress": svc.progress(mail),
                         "available": [{"id": c.id, "name": c.name} for c in svc.circuits_for(mail)]})


urlpatterns = [
    path("correspondence/circuits", circuits),
    path("correspondence/circuits/<int:pk>", circuits),
    path("correspondence/workflows", workflows),
    path("correspondence/mails/<uuid:pk>/circuit", mail_circuit),
]
