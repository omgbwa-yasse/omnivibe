"""Thin views: validate input, call a service or selector, serialize. No business rules here."""
from __future__ import annotations

from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from omni.core.audit import history

from .. import selectors
from ..services import mail as svc
from .serializers import (
    AnswerSerializer,
    AssignSerializer,
    DismissSerializer,
    DueDateSerializer,
    HistorySerializer,
    MailCreateSerializer,
    MailDetailSerializer,
    MailSerializer,
    MailUpdateSerializer,
)

LIST_PARAMS = [OpenApiParameter(p, str, description=d) for p, d in [
    ("entity", "Entity id"), ("direction", "in | out"), ("status__in", "Comma-separated statuses"),
    ("view", "open | overdue"), ("q", "Search in subject and number"), ("priority", "normal | urgent"),
    ("assigned_unit_id", "Unit id"), ("correspondent_id", "Contact id"), ("in_reply_to_id", "Mail id"),
    ("ordering", "date, number, due_on, status (prefix - for descending)"),
]]


class MailViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Mail register (module 116). One POST action per transition of docs/05-etats.md."""
    serializer_class = MailSerializer

    def get_queryset(self):
        qs = selectors.visible_mails(self.request.user)
        return selectors.filter_mails(qs, self.request.query_params) if self.action == "list" else qs

    def _detail(self, mail, code=status.HTTP_200_OK) -> Response:
        mail = selectors.visible_mails(self.request.user).filter(pk=mail.pk).first() or mail
        mail.allowed_actions = selectors.allowed_actions(self.request.user, mail)
        return Response(MailDetailSerializer(mail, context=self.get_serializer_context()).data, status=code)

    @extend_schema(parameters=LIST_PARAMS)
    def list(self, request, *args, **kwargs):
        """A11 — Follow the register."""
        return super().list(request, *args, **kwargs)

    @extend_schema(responses=MailDetailSerializer)
    def retrieve(self, request, *args, **kwargs):
        """A12 — Mail record with the actions the user can do now."""
        return self._detail(self.get_object())

    @extend_schema(request=MailCreateSerializer, responses={201: MailDetailSerializer})
    def create(self, request):
        """A01 / A02 — Register a mail."""
        s = MailCreateSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        mail = svc.register_mail(actor=request.user, **s.validated_data)
        return self._detail(mail, status.HTTP_201_CREATED)

    @extend_schema(request=MailUpdateSerializer, responses=MailDetailSerializer)
    def partial_update(self, request, pk=None):
        """A10 — Correct a mail. Unknown or locked fields are refused (422)."""
        mail = self.get_object()
        s = MailUpdateSerializer(data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        extra = set(request.data) - set(MailUpdateSerializer().fields)
        changes = {**s.validated_data, **{k: request.data[k] for k in extra}}
        return self._detail(svc.update_mail(mail=mail, actor=request.user, changes=changes))

    def _input(self, serializer_class):
        s = serializer_class(data=self.request.data)
        s.is_valid(raise_exception=True)
        return s.validated_data

    @extend_schema(request=AssignSerializer, responses=MailDetailSerializer)
    @action(detail=True, methods=["post"])
    def assign(self, request, pk=None):
        """A03 / A04 — Assign or reassign to a unit."""
        data = self._input(AssignSerializer)
        kwargs = {"due_on": data["due_on"]} if "due_on" in data else {}
        return self._detail(svc.assign_mail(mail=self.get_object(), unit_id=data["unit_id"], actor=request.user,
                                            **kwargs))

    @extend_schema(request=DueDateSerializer, responses=MailDetailSerializer)
    @action(detail=True, methods=["post"], url_path="due-date")
    def due_date(self, request, pk=None):
        """A05 — Set the answer due date."""
        data = self._input(DueDateSerializer)
        return self._detail(svc.set_due_date(mail=self.get_object(), due_on=data["due_on"], actor=request.user))

    @extend_schema(request=None, responses=MailDetailSerializer)
    @action(detail=True, methods=["post"])
    def start(self, request, pk=None):
        """A06 — Take in charge."""
        return self._detail(svc.start_mail(mail=self.get_object(), actor=request.user))

    @extend_schema(request=AnswerSerializer, responses={201: MailDetailSerializer})
    @action(detail=True, methods=["post"])
    def answer(self, request, pk=None):
        """A07 — Register the answer; returns the new outgoing mail."""
        reply = svc.answer_mail(mail=self.get_object(), actor=request.user, **self._input(AnswerSerializer))
        return self._detail(reply, status.HTTP_201_CREATED)

    @extend_schema(request=None, responses=MailDetailSerializer)
    @action(detail=True, methods=["post"])
    def close(self, request, pk=None):
        """A08 — Close."""
        return self._detail(svc.close_mail(mail=self.get_object(), actor=request.user))

    @extend_schema(request=DismissSerializer, responses=MailDetailSerializer)
    @action(detail=True, methods=["post"])
    def dismiss(self, request, pk=None):
        """A09 — File without action."""
        data = self._input(DismissSerializer)
        return self._detail(svc.dismiss_mail(mail=self.get_object(), reason=data["reason"], actor=request.user))

    @extend_schema(responses={(200, "application/pdf"): bytes})
    @action(detail=True, methods=["get"])
    def receipt(self, request, pk=None):
        """Acknowledgement of receipt of an incoming mail (template of module 121)."""
        mail = get_object_or_404(selectors.visible_mails(request.user).select_related("correspondent"), pk=pk)
        pdf = svc.receipt_pdf(mail=mail, actor=request.user)
        response = HttpResponse(pdf, content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="AR-{mail.number}.pdf"'
        response["X-Content-Type-Options"] = "nosniff"
        return response

    @extend_schema(responses=HistorySerializer(many=True))
    @action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        """A12 — Journal of the mail (module 6)."""
        mail = get_object_or_404(selectors.visible_mails(request.user), pk=pk)
        return Response(HistorySerializer(history(mail), many=True).data)
