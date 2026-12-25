"""Thin views: validate input, call a service or selector, serialize."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from omni.core.permissions import accessible_entities, ensure_perm, has_perm

from .. import discovery, selectors
from .. import permissions as perms
from .. import settings as conf
from ..models import DataCategory, LegalBasis
from ..services import breaches as brs
from ..services import registry as reg
from ..services import requests as reqs
from . import serializers as s


def _entity(request) -> int:
    raw = request.query_params.get("entity")
    if not raw or not accessible_entities(request.user).filter(pk=raw).exists():
        raise ValidationError({"entity": ["Choose an entity you have access to."]})
    return int(raw)


def _text(request, key: str) -> str:
    return str(request.data.get(key, "") or "")


def _int(value) -> int | None:
    try:
        return int(value) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _list(value) -> list:
    if value in (None, ""):
        return []
    if isinstance(value, str):
        return [v for v in value.split(",") if v]
    return list(value)


def _date(value, field: str) -> dt.date | None:
    if not value:
        return None
    try:
        return dt.date.fromisoformat(str(value))
    except ValueError:
        raise ValidationError({field: ["Use YYYY-MM-DD."]}) from None


def _datetime(value, field: str) -> dt.datetime | None:
    if not value:
        return None
    try:
        v = dt.datetime.fromisoformat(str(value))
    except ValueError:
        raise ValidationError({field: ["Use an ISO date and time."]}) from None
    return v if timezone.is_aware(v) else timezone.make_aware(v)


def _paged(request, rows: list) -> Response:
    return Response({"data": rows[:300], "total": len(rows)})


class ReferenceView(APIView):
    """GET /privacy/references?entity= — data categories, legal bases, the user's rights and the authority."""

    def get(self, request):
        e = _entity(request)
        return Response({
            "categories": [{"id": c.id, "code": c.code, "label": c.label(), "labels": c.labels,
                            "sensitive": c.sensitive, "is_active": c.is_active}
                           for c in DataCategory.objects.filter(entity_id=e)],
            "legal_bases": list(LegalBasis.values),
            "authority": conf.authority(e),
            "extension_days": conf.extension_days(e),
            "rights": {k: has_perm(request.user, p, entity_id=e) for k, p in
                       (("declare", perms.DECLARE), ("view", perms.VIEW), ("handle", perms.HANDLE),
                        ("manage", perms.MANAGE), ("report", perms.REPORT), ("admin", perms.ADMIN))},
        })


class CategorySaveView(APIView):
    def post(self, request):
        c = reg.save_category(actor=request.user, entity_id=_int(request.data.get("entity_id")) or 0,
                              code=_text(request, "code"), labels=request.data.get("labels") or {},
                              sensitive=request.data.get("sensitive", False),
                              is_active=request.data.get("is_active", True))
        return Response({"id": c.id}, status=status.HTTP_201_CREATED)


PROCESSING_FIELDS = (*reg.TEXT_FIELDS, "legal_basis", "dpia_required")


class ProcessingListView(APIView):
    """GET/POST /privacy/processings — F02; GET ?export=1 gives the full record (art. 30)."""

    def get(self, request):
        e = _entity(request)
        qs = selectors.visible_processings(request.user).filter(entity_id=e).prefetch_related("data_categories")
        if st := request.query_params.get("status"):
            qs = qs.filter(status=st)
        if request.query_params.get("export"):
            return Response([s.processing_detail(p, request.user) for p in qs])
        return _paged(request, [s.processing_row(p) for p in qs])

    def post(self, request):
        d = request.data
        fields = {k: d[k] for k in PROCESSING_FIELDS if k in d and k not in ("name", "legal_basis")}
        p = reg.create_processing(actor=request.user, entity_id=_int(d.get("entity_id")) or 0,
                                  name=_text(request, "name"), legal_basis=_text(request, "legal_basis"),
                                  category_ids=_list(d.get("category_ids")), unit_id=_int(d.get("unit_id")),
                                  owner_id=_int(d.get("owner_id")), **fields)
        return Response(s.processing_detail(p, request.user), status=status.HTTP_201_CREATED)


class ProcessingView(APIView):
    """GET/PATCH /privacy/processings/<id>; POST …/<step> for transitions and the impact assessment."""

    def _get(self, request, pk):
        return get_object_or_404(selectors.visible_processings(request.user), pk=pk)

    def get(self, request, pk):
        return Response(s.processing_detail(self._get(request, pk), request.user))

    def patch(self, request, pk):
        d = request.data
        fields = {k: d[k] for k in PROCESSING_FIELDS if k in d}
        for k in ("unit_id", "owner_id"):
            if k in d:
                fields[k] = _int(d.get(k))
        cats = _list(d.get("category_ids")) if "category_ids" in d else None
        p = reg.update_processing(actor=request.user, processing=self._get(request, pk), category_ids=cats, **fields)
        return Response(s.processing_detail(p, request.user))

    def post(self, request, pk, step: str):
        p = self._get(request, pk)
        d = request.data
        if step == "activate":
            reg.activate_processing(actor=request.user, processing=p)
        elif step == "review":
            reg.review_processing(actor=request.user, processing=p)
        elif step == "retire":
            reg.retire_processing(actor=request.user, processing=p, reason=_text(request, "reason"))
        elif step == "dpia":
            reg.save_dpia(actor=request.user, processing=p, necessity=_text(request, "necessity"),
                          risks=_text(request, "risks"), measures=_text(request, "measures"),
                          residual_risk=_text(request, "residual_risk"),
                          prior_consultation=d.get("prior_consultation", False))
        elif step == "dpia-submit":
            reg.submit_dpia(actor=request.user, processing=p)
        elif step == "dpia-review":
            reg.review_dpia(actor=request.user, processing=p, accepted=d.get("accepted") in (True, "true", "1"),
                            note=_text(request, "note"))
        else:
            return Response(status=status.HTTP_404_NOT_FOUND)
        p.refresh_from_db()
        return Response(s.processing_detail(p, request.user))


class RequestListView(APIView):
    """GET/POST /privacy/requests — F05."""

    def get(self, request):
        e = _entity(request)
        qs = selectors.visible_requests(request.user).filter(entity_id=e)
        state = request.query_params.get("state", "open")
        if state == "open":
            qs = qs.filter(status__in=("received", "in_progress"))
        elif state == "done":
            qs = qs.exclude(status__in=("received", "in_progress"))
        if request.query_params.get("scope") == "mine":
            qs = qs.filter(handler_id=request.user.pk)
        return _paged(request, [s.request_row(r) for r in qs])

    def post(self, request):
        d = request.data
        r = reqs.create_request(actor=request.user, entity_id=_int(d.get("entity_id")) or 0,
                                kind=_text(request, "kind"),
                                requester_name=_text(request, "requester_name"),
                                requester_contact=_text(request, "requester_contact"),
                                channel=_text(request, "channel"), description=_text(request, "description"),
                                received_on=_date(d.get("received_on"), "received_on"),
                                processing_ids=_list(d.get("processing_ids")))
        return Response(s.request_detail(r, request.user), status=status.HTTP_201_CREATED)


class RequestView(APIView):
    def _get(self, request, pk):
        return get_object_or_404(selectors.visible_requests(request.user), pk=pk)

    def get(self, request, pk):
        return Response(s.request_detail(self._get(request, pk), request.user))

    def patch(self, request, pk):
        d = request.data
        fields = {k: d[k] for k in ("requester_name", "requester_contact", "channel", "description") if k in d}
        if "processing_ids" in d:
            fields["processing_ids"] = _list(d.get("processing_ids"))
        r = reqs.update_request(actor=request.user, request=self._get(request, pk), **fields)
        return Response(s.request_detail(r, request.user))

    def post(self, request, pk, step: str):
        r = self._get(request, pk)
        a = request.user
        if step == "assign":
            reqs.assign_request(actor=a, request=r, handler_id=_int(request.data.get("handler_id")) or 0)
        elif step == "verify":
            reqs.verify_identity(actor=a, request=r, method=_text(request, "method"))
        elif step == "extend":
            reqs.extend_request(actor=a, request=r, days=request.data.get("days"), reason=_text(request, "reason"))
        elif step == "answer":
            reqs.answer_request(actor=a, request=r, response=_text(request, "response"))
        elif step == "reject":
            reqs.reject_request(actor=a, request=r, reason=_text(request, "reason"))
        elif step == "close":
            reqs.close_request(actor=a, request=r)
        elif step == "notes":
            reqs.add_note(actor=a, request=r, text=_text(request, "text"))
        else:
            return Response(status=status.HTTP_404_NOT_FOUND)
        r.refresh_from_db()
        return Response(s.request_detail(r, a))


class RequestFindView(APIView):
    """GET /privacy/requests/<id>/find?email=&phone=&name= — F07: where the person's data lives."""

    def get(self, request, pk):
        r = get_object_or_404(selectors.visible_requests(request.user), pk=pk)
        if "find" not in selectors.request_actions(request.user, r):
            return Response([])
        q = request.query_params
        return Response(discovery.find(r.entity_id, email=q.get("email", ""), phone=q.get("phone", ""),
                                       name=q.get("name", "") or r.requester_name))


class BreachListView(APIView):
    """GET/POST /privacy/breaches — F09 (any employee with privacy.declare reports)."""

    def get(self, request):
        e = _entity(request)
        qs = selectors.visible_breaches(request.user).filter(entity_id=e)
        if request.query_params.get("state", "open") == "open":
            qs = qs.exclude(status="closed")
        return _paged(request, [s.breach_row(b) for b in qs])

    def post(self, request):
        d = request.data
        b = brs.declare_breach(actor=request.user, entity_id=_int(d.get("entity_id")) or 0,
                               title=_text(request, "title"), description=_text(request, "description"),
                               discovered_at=_datetime(d.get("discovered_at"), "discovered_at"))
        return Response(s.breach_detail(b, request.user), status=status.HTTP_201_CREATED)


class BreachView(APIView):
    def _get(self, request, pk):
        return get_object_or_404(selectors.visible_breaches(request.user), pk=pk)

    def get(self, request, pk):
        return Response(s.breach_detail(self._get(request, pk), request.user))

    def post(self, request, pk, step: str):
        b = self._get(request, pk)
        a, d = request.user, request.data
        if step == "assess":
            brs.assess_breach(actor=a, breach=b, risk=_text(request, "risk"), nature=_list(d.get("nature")),
                              category_ids=_list(d.get("category_ids")), subjects_count=d.get("subjects_count"),
                              consequences=_text(request, "consequences"), measures=_text(request, "measures"),
                              processing_ids=_list(d.get("processing_ids")))
        elif step == "authority":
            brs.notify_authority(actor=a, breach=b, notified_at=_datetime(d.get("notified_at"), "notified_at"),
                                 reference=_text(request, "reference"), late_reason=_text(request, "late_reason"))
        elif step == "subjects":
            brs.notify_subjects(actor=a, breach=b, notified_at=_datetime(d.get("notified_at"), "notified_at"),
                                exemption=_text(request, "exemption"))
        elif step == "close":
            brs.close_breach(actor=a, breach=b)
        elif step == "notes":
            brs.add_note(actor=a, breach=b, text=_text(request, "text"))
        else:
            return Response(status=status.HTTP_404_NOT_FOUND)
        b.refresh_from_db()
        return Response(s.breach_detail(b, a))


class ReportView(APIView):
    """GET /privacy/reports/<code>?entity=&start=&end= — R01–R03."""

    def get(self, request, code: str):
        e = _entity(request)
        ensure_perm(request.user, perms.REPORT, entity_id=e)
        today = timezone.localdate()
        start = _date(request.query_params.get("start"), "start") or today.replace(month=1, day=1)
        end = _date(request.query_params.get("end"), "end") or today
        reports = {"registry": lambda: selectors.report_registry(e),
                   "requests": lambda: selectors.report_requests(e, start, end),
                   "breaches": lambda: selectors.report_breaches(e, start, end)}
        if code == "registry.pdf":
            from django.http import HttpResponse
            resp = HttpResponse(selectors.registry_pdf(e), content_type="application/pdf")
            resp["Content-Disposition"] = 'inline; filename="registre-des-traitements.pdf"'
            return resp
        if code not in reports:
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(reports[code]())
