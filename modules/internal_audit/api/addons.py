"""Endpoints of the add-ons (documents, risk register, committee, time). Thin: rights and rules in services."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from omni.core.permissions import PermissionDenied, ensure_perm

from .. import permissions as perms
from .. import selectors
from ..models import AuditDocument, CommitteeMeeting, RiskItem
from ..services import addons as svc
from .views import _entity, _ids, _int, _text


def _user(u) -> str | None:
    return (u.get_full_name() or u.get_username()) if u else None


def _audit(request, pk):
    return get_object_or_404(selectors.visible_audits(request.user), pk=pk)


def _doc(d: AuditDocument) -> dict:
    return {"id": str(d.id), "title": d.title, "size": d.size, "content_type": d.content_type,
            "finding_id": str(d.finding_id) if d.finding_id else None, "uploaded_by": _user(d.uploaded_by),
            "created_at": d.created_at}


class DocumentsView(APIView):
    def get(self, request, pk):
        a = _audit(request, pk)
        if not selectors.sees_working_papers(request.user, a):
            raise PermissionDenied(perms.AUDIT)
        return Response({"data": [_doc(d) for d in a.documents.select_related("uploaded_by")]})

    def post(self, request, pk):
        d = svc.add_document(actor=request.user, audit=_audit(request, pk), upload=request.FILES.get("file"),
                             title=_text(request, "title"), finding_id=request.data.get("finding_id") or None)
        return Response(_doc(d), status=status.HTTP_201_CREATED)


class DocumentView(APIView):
    def _get(self, request, pk) -> AuditDocument:
        d = get_object_or_404(AuditDocument.objects.select_related("audit"), pk=pk)
        if not selectors.visible_audits(request.user).filter(pk=d.audit_id).exists() or \
                not svc.can_read_document(request.user, d):
            raise PermissionDenied(perms.AUDIT)
        return d

    def get(self, request, pk):
        d = self._get(request, pk)
        return FileResponse(d.file.open("rb"), as_attachment=False, filename=d.title,
                            content_type=d.content_type or "application/octet-stream")

    def delete(self, request, pk):
        svc.remove_document(actor=request.user, doc=self._get(request, pk))
        return Response(status=status.HTTP_204_NO_CONTENT)


class TimeView(APIView):
    def get(self, request, pk):
        a = _audit(request, pk)
        if not selectors.sees_working_papers(request.user, a):
            raise PermissionDenied(perms.AUDIT)
        rows = [{"id": str(e.id), "date": e.date, "hours": e.hours, "activity": e.activity, "note": e.note,
                 "auditor": _user(e.auditor)} for e in a.time_entries.select_related("auditor")]
        return Response({"summary": svc.time_summary(a), "data": rows})

    def post(self, request, pk):
        try:
            day = dt.date.fromisoformat(str(request.data.get("date") or ""))
        except ValueError:
            raise ValidationError({"date": ["Use YYYY-MM-DD."]}) from None
        svc.log_time(actor=request.user, audit=_audit(request, pk), date=day, hours=request.data.get("hours"),
                     activity=_text(request, "activity") or "fieldwork", note=_text(request, "note"),
                     auditor_id=_int(request.data.get("auditor_id")))
        return self.get(request, pk)


class BudgetView(APIView):
    def post(self, request, pk):
        a = svc.set_budget(actor=request.user, audit=_audit(request, pk), hours=request.data.get("budget_hours"))
        return Response(svc.time_summary(a))


def _risk(r: RiskItem) -> dict:
    return {"id": str(r.id), "code": r.code, "title": r.title, "description": r.description,
            "area_id": r.area_id, "area_label": str(r.area) if r.area_id else None, "owner_id": r.owner_id,
            "owner": _user(r.owner), "likelihood": r.likelihood, "impact": r.impact, "score": r.score,
            "controls": r.controls, "residual_likelihood": r.residual_likelihood,
            "residual_impact": r.residual_impact, "residual_score": r.residual_score, "treatment": r.treatment,
            "assessed_on": r.assessed_on, "is_active": r.is_active}


class RisksView(APIView):
    def get(self, request):
        e = _entity(request)
        ensure_perm(request.user, perms.VIEW, entity_id=e)
        qs = RiskItem.objects.filter(entity_id=e).select_related("area", "owner")
        if request.query_params.get("all") != "1":
            qs = qs.filter(is_active=True)
        rows = sorted((_risk(r) for r in qs), key=lambda r: (-r["residual_score"], r["code"]))
        return Response({"data": rows, "heat_map": svc.heat_map(e)})

    def post(self, request):
        r = svc.save_risk(actor=request.user, entity_id=_int(request.data.get("entity_id")) or 0,
                          data=dict(request.data.items()))
        return Response(_risk(r), status=status.HTTP_201_CREATED)


class RiskView(APIView):
    def post(self, request, pk):
        r = get_object_or_404(RiskItem, pk=pk)
        return Response(_risk(svc.save_risk(actor=request.user, entity_id=r.entity_id,
                                            data=dict(request.data.items()), risk=r)))


def _meeting(m: CommitteeMeeting) -> dict:
    return {"id": str(m.id), "date": m.date, "title": m.title, "status": m.status, "attendees": m.attendees,
            "agenda": m.agenda, "minutes": m.minutes, "decisions": m.decisions,
            "audits": [{"id": str(a.id), "number": a.number, "title": a.title, "opinion": a.opinion}
                       for a in m.audits.all()]}


class CommitteeView(APIView):
    def get(self, request):
        e = _entity(request)
        ensure_perm(request.user, perms.REPORT, entity_id=e)
        return Response({"data": [_meeting(m) for m in
                                  CommitteeMeeting.objects.filter(entity_id=e).prefetch_related("audits")]})

    def post(self, request):
        data = {**dict(request.data.items()), "audit_ids": _ids(request.data.get("audit_ids"))}
        m = svc.save_meeting(actor=request.user, entity_id=_int(request.data.get("entity_id")) or 0, data=data)
        return Response(_meeting(m), status=status.HTTP_201_CREATED)


class MeetingView(APIView):
    def post(self, request, pk, op: str = ""):
        m = get_object_or_404(CommitteeMeeting, pk=pk)
        if op == "hold":
            m = svc.hold_meeting(actor=request.user, meeting=m, minutes=_text(request, "minutes"),
                                 decisions=_text(request, "decisions"))
        else:
            data = dict(request.data.items())
            if "audit_ids" in request.data:
                data["audit_ids"] = _ids(request.data.get("audit_ids"))
            m = svc.save_meeting(actor=request.user, entity_id=m.entity_id, data=data, meeting=m)
        return Response(_meeting(m))
