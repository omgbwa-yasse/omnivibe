"""Thin views of module 31: validate input, call a service or selector, serialize. No business rules here."""
from __future__ import annotations

import datetime as dt

from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action, api_view
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from omni.core.audit import history
from omni.core.permissions import PermissionDenied, accessible_entities
from omni.core.serializers import HistorySerializer

from .. import defaults, interop
from .. import models as m
from .. import permissions as perms
from ..selectors import can, can_on, contract_in_force, filter_employees, scoped, visible_employees
from ..services import career, contract as contracts, documents, employee as emp, reference, reports
from ..services.common import require_on
from . import serializers as s


def _input(serializer_class, request, **kw):
    ser = serializer_class(data=request.data, **kw)
    ser.is_valid(raise_exception=True)
    return ser.validated_data


def _entity(request) -> int:
    raw = request.query_params.get("entity") or (request.data.get("entity_id") if request.method != "GET" else None)
    if not raw or not accessible_entities(request.user).filter(pk=raw).exists():
        raise NotFound("entity")
    return int(raw)


def _sensitive_ok(request, employee: m.Employee) -> bool:
    return can_on(request.user, perms.VIEW_SENSITIVE, employee) or employee.user_id == request.user.pk


# ── Employees ─────────────────────────────────────────────────────────────────────────────────
EMPLOYEE_PARAMS = [OpenApiParameter(p, str, description=d) for p, d in [
    ("entity", "Entity id"), ("state", "working (default) | left | draft | all"), ("status", "Comma-separated"),
    ("unit", "Unit id"), ("employee_type", "Type id"), ("job", "Job id"), ("q", "Name, number, email, phone"),
    ("archived", "true to include archived"), ("ordering", "last_name, number, hired_on, created_at")]]


class EmployeeViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """F03 — employee files. Sensitive fields only with ?sensitive=true and the right (journaled, F19)."""
    serializer_class = s.EmployeeSerializer

    def get_queryset(self):
        qs = visible_employees(self.request.user)
        return filter_employees(qs, self.request.query_params) if self.action == "list" else qs

    def _detail(self, employee, code=status.HTTP_200_OK, sensitive=False):
        ctx = {**self.get_serializer_context(), "with_sensitive": sensitive}
        return Response(s.EmployeeSerializer(employee, context=ctx).data, status=code)

    @extend_schema(parameters=EMPLOYEE_PARAMS)
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @extend_schema(parameters=[OpenApiParameter("sensitive", bool)])
    def retrieve(self, request, *args, **kwargs):
        e = self.get_object()
        sensitive = request.query_params.get("sensitive") == "true" and _sensitive_ok(request, e)
        if sensitive:
            emp.log_sensitive_view(actor=request.user, employee=e)
        return self._detail(e, sensitive=sensitive)

    @extend_schema(request=s.EmployeeCreateSerializer, responses={201: s.EmployeeSerializer})
    def create(self, request):
        data = dict(_input(s.EmployeeCreateSerializer, request))
        entity_id, confirm = data.pop("entity_id"), data.pop("confirm_not_duplicate", "")
        e = emp.create_employee(actor=request.user, entity_id=entity_id, data=data, confirm_not_duplicate=confirm)
        emp.welcome(e, request.user)
        return self._detail(e, status.HTTP_201_CREATED)

    @extend_schema(request=s.EmployeeWriteSerializer, responses=s.EmployeeSerializer)
    def partial_update(self, request, pk=None):
        e = self.get_object()
        ser = s.EmployeeWriteSerializer(data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        changes = dict(ser.validated_data)
        e = emp.update_employee(actor=request.user, employee=e, changes=changes,
                                reason=str(request.data.get("reason", "")))
        return self._detail(e, sensitive=_sensitive_ok(request, e))

    def destroy(self, request, pk=None):
        emp.delete_draft_employee(actor=request.user, employee=self.get_object())
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=["get"])
    def duplicates(self, request):
        """RG05 — possible duplicates before creating (name + birth date, or numbers)."""
        entity_id = _entity(request)
        q = request.query_params
        birth = dt.date.fromisoformat(q["birth_date"]) if q.get("birth_date") else None
        found = emp.possible_duplicates(entity_id=entity_id, last_name=q.get("last_name", ""),
                                        first_names=q.get("first_names", ""), birth_date=birth,
                                        social_security_number=q.get("social_security_number", ""),
                                        id_number=q.get("id_number", ""))
        visible = set(visible_employees(request.user).values_list("pk", flat=True))
        return Response([{"id": str(e.pk), "name": e.full_name if e.pk in visible else "—", "number": e.number}
                         for e in found])

    @extend_schema(responses=HistorySerializer(many=True))
    @action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        return Response(HistorySerializer(history(self.get_object()), many=True).data)

    @action(detail=True, methods=["get"])
    def overview(self, request, pk=None):
        """Everything the file screen shows in one call (no N+1)."""
        e = self.get_object()
        sensitive = _sensitive_ok(request, e)
        ctx = {"request": request, "with_sensitive": sensitive}
        current = contract_in_force(e)
        return Response({
            "contracts": s.ContractSerializer(e.contracts.select_related("contract_type", "job", "unit", "employee"),
                                              many=True, context=ctx).data,
            "current_contract_id": str(current.pk) if current else None,
            "assignments": s.AssignmentSerializer(e.assignments.select_related("unit", "job", "position"),
                                                  many=True).data,
            "movements": s.MovementSerializer(e.movements.select_related("employee", "created_by"), many=True).data,
            "exits": s.ExitSerializer(e.exits.select_related("reason", "contract", "employee"), many=True).data,
            "dependents": s.DependentSerializer(e.dependents.all(), many=True).data if sensitive else None,
            "emergency_contacts": s.EmergencyContactSerializer(e.emergency_contacts.all(), many=True).data,
            "documents": s.DocumentSerializer(e.documents.exclude(status="deleted").select_related("document_type"),
                                              many=True).data,
            "missing_documents": documents.missing_required(e),
            "completeness": documents.completeness(e),
            "checklists": s.ChecklistRunSerializer(e.checklists.prefetch_related("items__done_by")
                                                   .select_related("template"), many=True).data,
        })

    @action(detail=True, methods=["post"])
    def dependents(self, request, pk=None):
        d = emp.save_dependent(actor=request.user, employee=self.get_object(),
                               data=_input(s.DependentSerializer, request))
        return Response(s.DependentSerializer(d).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="remove-dependent")
    def remove_dependent(self, request, pk=None):
        e = self.get_object()
        dep = get_object_or_404(m.Dependent, pk=request.data.get("dependent_id"), employee=e)
        emp.remove_dependent(actor=request.user, dependent=dep)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["post"], url_path="remove-emergency-contact")
    def remove_emergency_contact(self, request, pk=None):
        e = self.get_object()
        require_on(request.user, perms.CHANGE, e)
        get_object_or_404(m.EmergencyContact, pk=request.data.get("contact_id"), employee=e).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["post"], url_path="emergency-contacts")
    def emergency_contacts(self, request, pk=None):
        data = _input(s.EmergencyContactSerializer, request)
        c = emp.save_emergency_contact(actor=request.user, employee=self.get_object(), **data)
        return Response(s.EmergencyContactSerializer(c).data, status=status.HTTP_201_CREATED)

    @extend_schema(request=s.DocumentUploadSerializer, responses={201: s.DocumentSerializer})
    @action(detail=True, methods=["post"])
    def documents(self, request, pk=None):
        e = self.get_object()
        data = _input(s.DocumentUploadSerializer, request)
        dtype = get_object_or_404(m.DocumentType, pk=data["document_type_id"], entity_id=e.entity_id)
        d = documents.add_document(actor=request.user, employee=e, document_type=dtype, upload=data["file"],
                                   reference=data["reference"], issued_on=data["issued_on"],
                                   expires_on=data["expires_on"])
        return Response(s.DocumentSerializer(d).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def contracts(self, request, pk=None):
        """F05 — draft contract for this employee."""
        e = self.get_object()
        data = dict(_input(s.ContractWriteSerializer, request))
        c, warnings = contracts.create_contract(actor=request.user, employee=e, data=data)
        return Response({**s.ContractSerializer(c, context={"request": request, "with_sensitive": True}).data,
                         "warnings": warnings}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def movements(self, request, pk=None):
        """F11 — movement (submitted for approval when its kind requires it)."""
        e = self.get_object()
        data = _input(s.MovementSerializer, request)
        mv = career.create_movement(actor=request.user, employee=e, data=dict(data))
        return Response(s.MovementSerializer(mv).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def acting(self, request, pk=None):
        """F12 — interim on a position."""
        d = request.data
        a = career.start_acting(actor=request.user, employee=self.get_object(), unit_id=int(d["unit_id"]),
                                position_id=int(d["position_id"]) if d.get("position_id") else None,
                                starts_on=dt.date.fromisoformat(d["starts_on"]),
                                ends_on=dt.date.fromisoformat(d["ends_on"]) if d.get("ends_on") else None,
                                note=d.get("note", ""))
        return Response(s.AssignmentSerializer(a).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def exits(self, request, pk=None):
        """F13 — draft exit with the proposed notice."""
        e = self.get_object()
        d = _input(s.ExitSerializer, request)
        reason_ = get_object_or_404(m.ExitReason, pk=d["reason_id"], entity_id=e.entity_id)
        ex = career.start_exit(actor=request.user, employee=e, reason=reason_, notified_on=d["notified_on"],
                               motive=d.get("motive", ""), effective_on=d.get("effective_on"),
                               notice_days=request.data.get("notice_days"),
                               notice_override_reason=d.get("notice_override_reason", ""),
                               rehireable=d.get("rehireable"), rehire_note=d.get("rehire_note", ""))
        return Response(s.ExitSerializer(ex).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"], url_path="personal-data")
    def personal_data(self, request, pk=None):
        """F19 — full file for an access request."""
        return Response(emp.personal_data_export(actor=request.user, employee=self.get_object()))

    @action(detail=True, methods=["get"], url_path="attestation")
    def attestation(self, request, pk=None):
        """Employment attestation (PDF, module 121)."""
        from modules.documents.services import render_pdf

        from ..templates_def import ATTESTATION, context
        e = self.get_object()
        current = contract_in_force(e)
        if current is None:
            raise NotFound("contract")
        pdf = render_pdf(entity_id=e.entity_id, code=ATTESTATION, context=context(e, current))
        return _pdf(pdf, f"attestation-{e.number}.pdf")


def _pdf(content: bytes, name: str) -> HttpResponse:
    response = HttpResponse(content, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{name}"'
    return response


# ── Contracts, amendments, suspensions ────────────────────────────────────────────────────────
def visible_contracts(user):
    return m.Contract.objects.filter(employee__in=visible_employees(user)).select_related(
        "employee", "contract_type", "job", "unit")


class ContractViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = s.ContractSerializer

    def get_queryset(self):
        qs = visible_contracts(self.request.user)
        p = self.request.query_params
        if p.get("employee"):
            qs = qs.filter(employee_id=p["employee"])
        if p.get("entity"):
            qs = qs.filter(entity_id=p["entity"])
        if p.get("status"):
            qs = qs.filter(status__in=p["status"].split(","))
        if p.get("ending_before"):
            qs = qs.filter(ends_on__lte=p["ending_before"])
        return qs.order_by("-starts_on")

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["with_sensitive"] = False
        return ctx

    def _detail(self, c, code=status.HTTP_200_OK, warnings=None):
        c = self.get_queryset().filter(pk=c.pk).first() or c
        data = s.ContractSerializer(c, context={"request": self.request,
                                                "with_sensitive": _sensitive_ok(self.request, c.employee)}).data
        return Response({**data, "warnings": warnings or []}, status=code)

    def retrieve(self, request, *args, **kwargs):
        c = self.get_object()
        data = self._detail(c).data
        data["amendments"] = s.AmendmentSerializer(c.amendments.all(), many=True).data
        data["suspensions"] = s.SuspensionSerializer(c.suspensions.select_related("reason"), many=True).data
        return Response(data)

    def partial_update(self, request, pk=None):
        ser = s.ContractWriteSerializer(data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        c, w = contracts.update_contract(actor=request.user, contract=self.get_object(),
                                         changes=dict(ser.validated_data))
        return self._detail(c, warnings=w)

    @action(detail=True, methods=["post"])
    def hire(self, request, pk=None):
        """F10 — record the hiring of this draft contract (checklist, movement, account)."""
        c = self.get_object()
        career.hire(actor=request.user, contract=c, create_user=bool(request.data.get("create_user")))
        return self._detail(c)

    @action(detail=True, methods=["post"])
    def sign(self, request, pk=None):
        d = _input(s.DateSerializer, request)
        return self._detail(contracts.sign_contract(actor=request.user, contract=self.get_object(),
                                                    signed_on=d["date"]))

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        d = _input(s.ReasonSerializer, request)
        return self._detail(contracts.cancel_contract(actor=request.user, contract=self.get_object(),
                                                      reason=d["reason"]))

    @action(detail=True, methods=["post"])
    def renew(self, request, pk=None):
        """S03 — renewal (same type) or conversion (other type, e.g. CDI)."""
        c = self.get_object()
        d = request.data
        ctype = get_object_or_404(m.ContractType, pk=d["contract_type_id"], entity_id=c.entity_id) \
            if d.get("contract_type_id") else None
        new, w = contracts.renew_contract(actor=request.user, contract=c,
                                          starts_on=dt.date.fromisoformat(d["starts_on"]),
                                          ends_on=dt.date.fromisoformat(d["ends_on"]) if d.get("ends_on") else None,
                                          contract_type=ctype)
        return self._detail(new, status.HTTP_201_CREATED, w)

    @action(detail=True, methods=["post"])
    def amendments(self, request, pk=None):
        c = self.get_object()
        data = dict(_input(s.AmendmentSerializer, request))
        a, w = contracts.create_amendment(actor=request.user, contract=c, data=data)
        return Response({**s.AmendmentSerializer(a).data, "warnings": w}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def suspend(self, request, pk=None):
        c = self.get_object()
        d = _input(s.SuspensionSerializer, request)
        reason_ = get_object_or_404(m.SuspensionReason, pk=d["reason_id"], entity_id=c.entity_id)
        sus = contracts.suspend_contract(actor=request.user, contract=c, reason=reason_, starts_on=d["starts_on"],
                                         planned_end=d.get("planned_end"), note=d.get("note", ""))
        return Response(s.SuspensionSerializer(sus).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="confirm-probation")
    def confirm_probation(self, request, pk=None):
        return self._detail(contracts.confirm_probation(actor=request.user, contract=self.get_object()))

    @action(detail=True, methods=["post"], url_path="renew-probation")
    def renew_probation(self, request, pk=None):
        d = _input(s.DateSerializer, request)
        if not d["date"]:
            from django.core.exceptions import ValidationError
            raise ValidationError({"date": ["Give the new end of probation."]})
        return self._detail(contracts.renew_probation(actor=request.user, contract=self.get_object(),
                                                      new_end=d["date"]))

    @action(detail=True, methods=["get"])
    def pdf(self, request, pk=None):
        """Contract document from the entity's template (module 121)."""
        from modules.documents.services import render_pdf

        from ..templates_def import CONTRACT, context
        c = self.get_object()
        if not _sensitive_ok(request, c.employee):
            raise PermissionDenied(perms.VIEW_SENSITIVE)
        return _pdf(render_pdf(entity_id=c.entity_id, code=CONTRACT, context=context(c.employee, c)),
                    f"{c.number}.pdf")


class AmendmentViewSet(mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = s.AmendmentSerializer

    def get_queryset(self):
        return m.ContractAmendment.objects.filter(contract__in=visible_contracts(self.request.user))

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        return Response(s.AmendmentSerializer(contracts.approve_amendment(actor=request.user,
                                                                          amendment=self.get_object())).data)

    @action(detail=True, methods=["post"])
    def sign(self, request, pk=None):
        d = _input(s.DateSerializer, request)
        return Response(s.AmendmentSerializer(contracts.sign_amendment(actor=request.user, amendment=self.get_object(),
                                                                       signed_on=d["date"])).data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        return Response(s.AmendmentSerializer(contracts.cancel_amendment(actor=request.user,
                                                                         amendment=self.get_object())).data)


class SuspensionViewSet(mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = s.SuspensionSerializer

    def get_queryset(self):
        return m.ContractSuspension.objects.filter(contract__in=visible_contracts(self.request.user))

    @action(detail=True, methods=["post"])
    def resume(self, request, pk=None):
        d = _input(s.DateSerializer, request)
        return Response(s.SuspensionSerializer(contracts.resume_contract(actor=request.user,
                                                                         suspension=self.get_object(),
                                                                         on=d["date"])).data)


# ── Movements, interims, exits ────────────────────────────────────────────────────────────────
class MovementViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = s.MovementSerializer

    def get_queryset(self):
        qs = m.CareerMovement.objects.filter(employee__in=visible_employees(self.request.user)).select_related(
            "employee", "created_by")
        p = self.request.query_params
        if p.get("entity"):
            qs = qs.filter(entity_id=p["entity"])
        if p.get("status"):
            qs = qs.filter(status__in=p["status"].split(","))
        if p.get("employee"):
            qs = qs.filter(employee_id=p["employee"])
        return qs

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        return Response(s.MovementSerializer(career.approve_movement(actor=request.user,
                                                                     movement=self.get_object())).data)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        d = _input(s.ReasonSerializer, request)
        return Response(s.MovementSerializer(career.reject_movement(actor=request.user, movement=self.get_object(),
                                                                    reason=d["reason"])).data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        return Response(s.MovementSerializer(career.cancel_movement(actor=request.user,
                                                                    movement=self.get_object())).data)


class AssignmentViewSet(mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = s.AssignmentSerializer

    def get_queryset(self):
        return m.JobAssignment.objects.filter(employee__in=visible_employees(self.request.user))

    @action(detail=True, methods=["post"], url_path="end-acting")
    def end_acting(self, request, pk=None):
        d = _input(s.DateSerializer, request)
        return Response(s.AssignmentSerializer(career.end_acting(actor=request.user, assignment=self.get_object(),
                                                                 on=d["date"])).data)


class ExitViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = s.ExitSerializer

    def get_queryset(self):
        qs = m.Exit.objects.filter(employee__in=visible_employees(self.request.user)).select_related(
            "employee", "reason", "contract")
        if st := self.request.query_params.get("status"):
            qs = qs.filter(status__in=st.split(","))
        if ent := self.request.query_params.get("entity"):
            qs = qs.filter(entity_id=ent)
        return qs

    @action(detail=True, methods=["post"])
    def notify(self, request, pk=None):
        return Response(s.ExitSerializer(career.notify_exit(actor=request.user, exit=self.get_object())).data)

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        return Response(s.ExitSerializer(career.approve_exit(actor=request.user, exit=self.get_object())).data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        d = _input(s.ReasonSerializer, request)
        return Response(s.ExitSerializer(career.cancel_exit(actor=request.user, exit=self.get_object(),
                                                            reason=d["reason"])).data)

    @action(detail=True, methods=["get"])
    def certificate(self, request, pk=None):
        """Work certificate (N1) — available once the exit is effective."""
        from modules.documents.services import render_pdf

        from ..templates_def import CERTIFICATE, context
        ex = self.get_object()
        if ex.status != m.Exit.Status.EFFECTIVE:
            raise NotFound("certificate")
        return _pdf(render_pdf(entity_id=ex.entity_id, code=CERTIFICATE, context=context(ex.employee)),
                    f"certificat-{ex.employee.number}.pdf")


# ── Documents and checklists ──────────────────────────────────────────────────────────────────
class DocumentViewSet(mixins.RetrieveModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet):
    serializer_class = s.DocumentSerializer

    def get_queryset(self):
        return m.EmployeeDocument.objects.filter(employee__in=visible_employees(self.request.user)).exclude(
            status="deleted").select_related("employee", "document_type")

    def destroy(self, request, pk=None):
        documents.delete_document(actor=request.user, document=self.get_object())
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        """T12 — served after the right check; confidential types need hr.view_sensitive."""
        d = self.get_object()
        if not documents.can_read_document(request.user, d):
            raise PermissionDenied(perms.VIEW_SENSITIVE)
        from omni.core import audit
        audit.log(actor=request.user, action="hr.document_read", obj=d.employee, data={"document": str(d.pk)})
        return FileResponse(d.file.open("rb"), as_attachment=True, filename=d.original_name)


class ChecklistItemViewSet(viewsets.GenericViewSet):
    serializer_class = s.ChecklistItemSerializer

    def get_queryset(self):
        return m.ChecklistItem.objects.filter(run__employee__in=visible_employees(self.request.user))

    @action(detail=True, methods=["post"])
    def check(self, request, pk=None):
        item = career.check_item(actor=request.user, item=self.get_object(), done=request.data.get("done", True)
                                 not in (False, "false", 0), note=str(request.data.get("note", "")))
        return Response(s.ChecklistItemSerializer(item).data)


# ── Reference data (F01, F02, F21) ────────────────────────────────────────────────────────────
REFERENCES = {
    "job-families": m.JobFamily, "jobs": m.Job, "agreements": m.CollectiveAgreement, "pay-grades": m.PayGrade,
    "probation-rules": m.ProbationRule, "notice-rules": m.NoticeRule, "employee-types": m.EmployeeType,
    "contract-types": m.ContractType, "suspension-reasons": m.SuspensionReason, "exit-reasons": m.ExitReason,
    "document-types": m.DocumentType, "document-requirements": m.DocumentRequirement,
    "checklist-templates": m.ChecklistTemplate, "metadata": m.MetadataDefinition,
}


def _reference_viewset(model_cls):
    serializer = s.reference_serializer(model_cls)

    class ReferenceViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.DestroyModelMixin,
                           viewsets.GenericViewSet):
        serializer_class = serializer
        pagination_class = None

        def get_queryset(self):
            user = self.request.user
            entity_ids = [e for e in accessible_entities(user).values_list("pk", flat=True)
                          if can(user, perms.VIEW, entity_id=e, unit_id=None)
                          or can(user, perms.MANAGE_REFERENCE, entity_id=e, unit_id=None)
                          or scoped(m.Employee.objects.filter(entity_id=e), user, perms.VIEW).exists()]
            qs = model_cls.objects.filter(entity_id__in=entity_ids)
            if ent := self.request.query_params.get("entity"):
                qs = qs.filter(entity_id=ent)
            if self.request.query_params.get("active") == "true" and hasattr(model_cls, "is_active"):
                qs = qs.filter(is_active=True)
            return qs

        def create(self, request):
            entity_id = _entity(request)
            ser = serializer(data=request.data)
            ser.is_valid(raise_exception=True)
            if model_cls is m.PayGrade:
                obj = reference.add_pay_grade(actor=request.user, **{k: v for k, v in ser.validated_data.items()
                                                                     if k != "is_system"})
            else:
                obj = reference.save_reference(actor=request.user, model=model_cls, entity_id=entity_id,
                                               data=dict(ser.validated_data))
            return Response(serializer(obj).data, status=status.HTTP_201_CREATED)

        def partial_update(self, request, pk=None):
            obj = self.get_object()
            if model_cls is m.PayGrade:
                raise PermissionDenied("hr.pay_grades_are_dated")   # RG02: add a dated row instead
            ser = serializer(obj, data=request.data, partial=True)
            ser.is_valid(raise_exception=True)
            obj = reference.save_reference(actor=request.user, model=model_cls, entity_id=obj.entity_id,
                                           data=dict(ser.validated_data), instance=obj)
            return Response(serializer(obj).data)

        def destroy(self, request, pk=None):
            reference.delete_reference(actor=request.user, instance=self.get_object())
            return Response(status=status.HTTP_204_NO_CONTENT)

        @action(detail=True, methods=["get", "post"])
        def items(self, request, pk=None):
            """F10 — lines of a checklist template (GET list, POST add, POST {remove: id})."""
            tpl = self.get_object()
            if not isinstance(tpl, m.ChecklistTemplate):
                raise NotFound("items")
            if request.method == "POST":
                if request.data.get("remove"):
                    reference.remove_checklist_item(actor=request.user, template=tpl,
                                                    item_id=int(request.data["remove"]))
                else:
                    reference.save_checklist_item(actor=request.user, template=tpl,
                                                  label=str(request.data.get("label", "")),
                                                  due_days=int(request.data.get("due_days") or 0),
                                                  code=str(request.data.get("code", "")))
            return Response([{"id": i.pk, "code": i.code, "label": i.label, "due_days": i.due_days}
                             for i in tpl.items.order_by("order", "pk")])

        @action(detail=True, methods=["post"])
        def archive(self, request, pk=None):
            obj = reference.archive_reference(actor=request.user, instance=self.get_object(),
                                              active=bool(request.data.get("active", False)))
            return Response(serializer(obj).data)

    ReferenceViewSet.__name__ = f"{model_cls.__name__}ViewSet"
    return ReferenceViewSet


# ── Reports, register, export, configuration ─────────────────────────────────────────────────
def _report_scope(request, permission: str = perms.REPORT):
    entity_id = _entity(request)
    if not can(request.user, permission, entity_id=entity_id, unit_id=None) and not scoped(
            m.Employee.objects.filter(entity_id=entity_id), request.user, permission).exists():
        raise PermissionDenied(permission)
    return entity_id, visible_employees(request.user).filter(entity_id=entity_id)


def _day(value, default: dt.date) -> dt.date:
    return dt.date.fromisoformat(value) if value else default


@api_view(["GET"])
def report(request, name: str):
    """R02–R10 and F22."""
    today = timezone.localdate()
    p = request.query_params
    permission = perms.VIEW if name in ("deadlines", "completeness") else perms.REPORT
    entity_id, emps = _report_scope(request, permission)
    start, end = _day(p.get("start"), today.replace(month=1, day=1)), _day(p.get("end"), today)
    on = _day(p.get("date"), today)
    builders = {
        "dashboard": lambda: reports.dashboard(emps, entity_id, on),
        "headcount": lambda: reports.headcount(emps, entity_id, on),
        "flows": lambda: reports.entries_exits(emps, entity_id, start, end),
        "turnover": lambda: reports.turnover(emps, entity_id, start, end),
        "pyramid": lambda: reports.pyramid(emps, entity_id, on),
        "deadlines": lambda: reports.deadlines(emps, int(p.get("days", 30)), on),
        "completeness": lambda: reports.completeness_report(emps),
        "vacancies": lambda: reports.vacancies(entity_id, on),
        "breakdown": lambda: reports.breakdown(emps, on),
        "dsmo": lambda: reports.dsmo(entity_id, int(p.get("year", today.year - 1))),
    }
    if name not in builders:
        raise NotFound(name)
    return Response(builders[name]())


@api_view(["GET", "POST"])
def register(request):
    """R01 / F17 — GET current register, POST freeze it (SHA-256)."""
    entity_id, _emps = _report_scope(request)
    if request.method == "POST":
        snap = reports.freeze_register(actor=request.user, entity_id=entity_id)
        return Response({"id": str(snap.pk), "digest": snap.digest, "as_of": snap.as_of}, status=201)
    rows = reports.register_rows(entity_id)
    if not can(request.user, perms.VIEW_SENSITIVE, entity_id=entity_id, unit_id=None):
        for r in rows:
            r.pop("social_security_number", None)
    snaps = [{"id": str(x.pk), "as_of": x.as_of, "digest": x.digest, "valid": reports.verify_register(x)}
             for x in m.RegisterSnapshot.objects.filter(entity_id=entity_id)[:20]]
    return Response({"rows": rows, "snapshots": snaps})


@api_view(["GET"])
def export(request):
    """F18 — CSV or HR Open Standards JSON of the visible employees (sensitive columns with the right)."""
    entity_id, emps = _report_scope(request, perms.EXPORT)
    emps = filter_employees(emps, request.query_params)
    sensitive = request.query_params.get("sensitive") == "true" and can(
        request.user, perms.VIEW_SENSITIVE, entity_id=entity_id, unit_id=None)
    from omni.core import audit
    from omni.core.models import Entity
    audit.log(actor=request.user, action="hr.exported", obj=Entity.objects.get(pk=entity_id),
              data={"format": request.query_params.get("format", "csv"), "sensitive": sensitive,
                    "rows": emps.count()})
    if request.query_params.get("format") == "json":
        return Response(interop.to_hr_open(emps, with_sensitive=sensitive))
    response = HttpResponse(interop.to_csv(emps, with_sensitive=sensitive), content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="employes.csv"'
    return response


@api_view(["POST"])
def install_defaults(request):
    """T11 — install the missing default references (idempotent)."""
    entity_id = _entity(request)
    if not can(request.user, perms.ADMIN, entity_id=entity_id, unit_id=None):
        raise PermissionDenied(perms.ADMIN)
    return Response(defaults.install(entity_id))


@api_view(["GET", "POST"])
def scopes(request):
    """F20 — delegated HR scopes of the entity."""
    entity_id = _entity(request)
    if not can(request.user, perms.ADMIN, entity_id=entity_id, unit_id=None):
        raise PermissionDenied(perms.ADMIN)
    if request.method == "POST":
        d = request.data
        emp.set_scope(actor=request.user, entity_id=entity_id, user_id=int(d["user_id"]), unit_id=int(d["unit_id"]),
                      include_children=d.get("include_children", True) not in (False, "false"),
                      valid_from=_day(d.get("valid_from"), None) if d.get("valid_from") else None,  # type: ignore
                      valid_until=_day(d.get("valid_until"), None) if d.get("valid_until") else None)  # type: ignore
    return Response([{"id": str(x.pk), "user_id": x.user_id, "user": x.user.get_full_name() or x.user.username,
                      "unit_id": x.unit_id, "unit": x.unit.name, "include_children": x.include_children,
                      "valid_from": x.valid_from, "valid_until": x.valid_until}
                     for x in m.HrScope.objects.filter(entity_id=entity_id).select_related("user", "unit")])
