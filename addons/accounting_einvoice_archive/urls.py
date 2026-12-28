"""GET accounting_einvoice_archive/verify — check the whole chain of the entity."""
from django.http import JsonResponse
from django.urls import path

from omni.api import _auth
from omni.core.permissions import has_perm
from omni.sector import module_urls

from . import services as s
from .models import Sealed


def verify(request):
    if denied := _auth(request):
        return denied
    entity_id = request.GET.get("entity")
    try:
        entity_id = int(entity_id)
    except (TypeError, ValueError):
        return JsonResponse({"message": "entity required"}, status=400)
    if not has_perm(request.user, "accounting_einvoice_archive.view", entity_id=entity_id):
        return JsonResponse({"message": "Forbidden"}, status=403)
    return JsonResponse(s.verify(entity_id))


urlpatterns = [path("accounting_einvoice_archive/verify", verify)] + module_urls(
    "omni_accounting_einvoice_archive", "accounting_einvoice_archive", [(Sealed, "check", s.check)])
