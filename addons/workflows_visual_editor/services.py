"""Visual editor of the circuits: steps as boxes, transitions as arrows, moved by drag and drop.

No module changes: the steps and transitions are created, changed and removed through the endpoints of module
16 (its checks: draft only, same circuit, no loop on itself…). The add-on keeps the positions, and writes the
BPMN 2.0 export of the drawing into the circuit's own « bpmn_xml » field, foreseen for it by module 16.

RG01 — only a draft circuit can be changed, by a holder of the right to change circuits.
RG02 — positions stay inside the canvas (0..4000 × 0..3000).
RG03 — the BPMN export has a start event before the first step, a user task per step, a sequence flow per
transition (with its outcome), and an end event for the exits without target.
"""
from __future__ import annotations

import json
from xml.sax.saxutils import escape, quoteattr

from django.http import JsonResponse

from modules.workflows.models import WorkflowDefinition
from omni.api import _auth
from omni.core.permissions import has_perm

from .models import Layout

VIEW, CHANGE = "workflows.view_workflowdefinition", "workflows.change_workflowdefinition"
W, H = 160, 70


def _positions(d: WorkflowDefinition) -> dict:
    saved = getattr(Layout.objects.filter(definition=d).first(), "positions", {}) or {}
    out = {}
    for i, s in enumerate(d.steps.order_by("order", "pk")):
        out[str(s.pk)] = saved.get(str(s.pk)) or {"x": 80 + i * 220, "y": 120 + (i % 2) * 40}
    return out


def graph(d: WorkflowDefinition, user) -> dict:
    return {
        "id": d.pk, "name": d.name, "status": d.status, "version": d.version,
        "editable": d.status == "draft" and has_perm(user, CHANGE, entity_id=d.entity_id),
        "steps": [{"id": s.pk, "key": s.key, "name": s.name, "kind": s.kind, "assignment": s.assignment,
                   "order": s.order} for s in d.steps.order_by("order", "pk")],
        "transitions": [{"id": t.pk, "source": t.source_id, "target": t.target_id, "outcome": t.outcome,
                         "name": t.name, "is_default": t.is_default} for t in d.transitions.all()],
        "positions": _positions(d),
    }


def bpmn(d: WorkflowDefinition) -> str:
    pos = _positions(d)
    steps = list(d.steps.order_by("order", "pk"))
    nodes, flows, shapes, edges = [], [], [], []
    pid = f"Process_{d.code}"
    nodes.append('<bpmn:startEvent id="start" name="Début"/>')
    if steps:
        flows.append(f'<bpmn:sequenceFlow id="f_start" sourceRef="start" targetRef="step_{steps[0].pk}"/>')
        p0 = pos[str(steps[0].pk)]
        shapes.append(f'<bpmndi:BPMNShape id="s_start" bpmnElement="start"><dc:Bounds x="{p0["x"] - 80}" '
                      f'y="{p0["y"] + 17}" width="36" height="36"/></bpmndi:BPMNShape>')
    ends = 0
    for s in steps:
        p = pos[str(s.pk)]
        nodes.append(f'<bpmn:userTask id="step_{s.pk}" name={quoteattr(s.name)}/>')
        shapes.append(f'<bpmndi:BPMNShape id="s_{s.pk}" bpmnElement="step_{s.pk}"><dc:Bounds x="{p["x"]}" '
                      f'y="{p["y"]}" width="{W}" height="{H}"/></bpmndi:BPMNShape>')
    for t in d.transitions.all().order_by("order", "pk"):
        target = f"step_{t.target_id}" if t.target_id else f"end_{t.pk}"
        if not t.target_id:
            ends += 1
            p = pos[str(t.source_id)]
            label = "Rejeté" if t.outcome == "rejected" else "Fin"
            nodes.append(f'<bpmn:endEvent id="end_{t.pk}" name="{label}"/>')
            shapes.append(f'<bpmndi:BPMNShape id="s_end_{t.pk}" bpmnElement="end_{t.pk}"><dc:Bounds '
                          f'x="{p["x"] + W + 60}" y="{p["y"] + 17 + (40 if t.outcome == "rejected" else 0)}" '
                          f'width="36" height="36"/></bpmndi:BPMNShape>')
        name = t.name or ("Approuvé" if t.outcome == "approved" else "Rejeté")
        flows.append(f'<bpmn:sequenceFlow id="flow_{t.pk}" name={quoteattr(name)} sourceRef="step_{t.source_id}" '
                     f'targetRef="{target}"/>')
        edges.append(f'<bpmndi:BPMNEdge id="e_{t.pk}" bpmnElement="flow_{t.pk}"/>')
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL" '
            'xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI" xmlns:dc="http://www.omg.org/spec/DD/20100524/DC" '
            f'id="Definitions_{d.pk}" targetNamespace="https://omni.local/workflows">\n'
            f'<bpmn:process id={quoteattr(pid)} name={quoteattr(d.name)} isExecutable="false">\n'
            + "\n".join(nodes + flows) + "\n</bpmn:process>\n"
            f'<bpmndi:BPMNDiagram id="Diagram_{d.pk}"><bpmndi:BPMNPlane id="Plane_{d.pk}" bpmnElement={quoteattr(pid)}>\n'
            + "\n".join(shapes + edges) + "\n</bpmndi:BPMNPlane></bpmndi:BPMNDiagram>\n</bpmn:definitions>\n")


def save_positions(d: WorkflowDefinition, user, positions: dict) -> dict:
    if d.status != "draft" or not has_perm(user, CHANGE, entity_id=d.entity_id):
        raise PermissionError("RG01")
    ids = {str(i) for i in d.steps.values_list("pk", flat=True)}
    clean = {}
    for k, v in (positions or {}).items():
        if str(k) in ids and isinstance(v, dict):
            clean[str(k)] = {"x": max(0, min(4000, int(v.get("x", 0)))), "y": max(0, min(3000, int(v.get("y", 0))))}
    Layout.objects.update_or_create(definition=d, defaults={"positions": clean})
    WorkflowDefinition.objects.filter(pk=d.pk).update(bpmn_xml=bpmn(d))
    return graph(d, user)


def graph_view(request, pk: int):
    if denied := _auth(request):
        return denied
    d = WorkflowDefinition.objects.filter(pk=pk).first()
    if d is None or not has_perm(request.user, VIEW, entity_id=d.entity_id):
        return JsonResponse({"message": "Not found"}, status=404)
    if request.method == "POST":
        try:
            body = json.loads(request.body or "{}")
            return JsonResponse(save_positions(d, request.user, body.get("positions", {})))
        except PermissionError:
            return JsonResponse({"message": "Seul un circuit en brouillon peut être modifié."}, status=403)
        except (ValueError, TypeError):
            return JsonResponse({"errors": {"positions": ["Positions illisibles."]}}, status=422)
    return JsonResponse(graph(d, request.user))


def bpmn_view(request, pk: int):
    from django.http import HttpResponse
    if denied := _auth(request):
        return denied
    d = WorkflowDefinition.objects.filter(pk=pk).first()
    if d is None or not has_perm(request.user, VIEW, entity_id=d.entity_id):
        return JsonResponse({"message": "Not found"}, status=404)
    resp = HttpResponse(d.bpmn_xml or bpmn(d), content_type="application/xml")
    resp["Content-Disposition"] = f'attachment; filename="{escape(d.code)}-v{d.version}.bpmn"'
    return resp
