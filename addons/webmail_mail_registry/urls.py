"""Route of the add-on: register a received e-mail as incoming mail of module 116."""

import json

from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from modules.webmail.models import EmailMessage
from omni.core.permissions import PermissionDenied, accessible_entities
from omni.vertical import _error

from . import services


@csrf_exempt
def register_view(request, pk: int):
    from omni.api import _auth
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    ids = accessible_entities(request.user).values_list("id", flat=True)
    m = EmailMessage.objects.filter(pk=pk, entity_id__in=ids).first()
    if m is None:
        return JsonResponse({"message": "Not found"}, status=404)
    body = json.loads(request.body or b"{}")
    try:
        link = services.register(message=m, actor=request.user, unit_id=body.get("unit_id"))
    except (PermissionDenied, ValidationError) as e:
        return _error(e)
    return JsonResponse({"mail_id": link.mail_id, "number": link.mail_number}, status=201)


urlpatterns = [path("webmail_mail_registry/<int:pk>/register", register_view)]
