"""Business errors shared by module services, and their mapping to API responses."""
from __future__ import annotations

from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

from .permissions import PermissionDenied


class InvalidTransition(Exception):
    """A state change that the module's state diagram forbids."""

    def __init__(self, current: str, action: str):
        super().__init__(f"Action “{action}” is not allowed from state “{current}”.")
        self.current = current
        self.action = action


def exception_handler(exc, context):
    """DRF handler: business errors become the same JSON shape as validation errors.

    Shape understood by outlet-orm's ApiValidationError: {"message": ..., "errors": {field: [..]}}.
    """
    if isinstance(exc, PermissionDenied):
        return Response({"message": _("You do not have the right to do this."), "permission": exc.permission},
                        status=status.HTTP_403_FORBIDDEN)
    if isinstance(exc, InvalidTransition):
        msg = _("This action is not possible in the current state of the record.")
        return Response({"message": msg, "errors": {"status": [msg]}, "action": exc.action, "state": exc.current},
                        status=status.HTTP_409_CONFLICT)
    if isinstance(exc, ValidationError):
        errors = exc.message_dict if hasattr(exc, "error_dict") else {"__all__": exc.messages}
        return Response({"message": _("Please correct the highlighted fields."), "errors": errors}, status=422)
    response = drf_exception_handler(exc, context)
    if response is not None and isinstance(response.data, dict) and response.status_code == 400:
        response.data = {"message": _("Please correct the highlighted fields."), "errors": response.data}
        response.status_code = 422
    elif response is not None and isinstance(response.data, dict) and "detail" in response.data:
        response.data = {"message": str(response.data["detail"])}
    return response
