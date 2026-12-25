import json

from django.core.exceptions import PermissionDenied, ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from modules.payments.models import Payment
from omni.api import _auth
from omni.core.permissions import PermissionDenied as OmniDenied
from omni.core.permissions import accessible_entities

from . import services as s


@csrf_exempt
def send(request, pk: int):
    if denied := _auth(request):
        return denied
    p = Payment.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).select_related("party").first()
    if p is None:
        return JsonResponse({"message": "Not found"}, status=404)
    try:
        if request.method == "GET":
            return JsonResponse(s.preview(actor=request.user, payment=p))
        data = json.loads(request.body or b"{}")
        row = s.send(actor=request.user, payment=p, channel=str(data.get("channel", "")), to=str(data.get("to", "")))
    except (PermissionDenied, OmniDenied):
        return JsonResponse({"message": "Forbidden"}, status=403)
    except ValidationError as e:
        errors = getattr(e, "message_dict", None) or {"__all__": e.messages}
        return JsonResponse({"message": " ".join(m for v in errors.values() for m in v), "errors": errors},
                            status=422)
    except ValueError:
        return JsonResponse({"message": "Invalid JSON"}, status=400)
    return JsonResponse({"channel": row.channel, "to": row.to, "status": row.status, "error": row.error})


urlpatterns = [path("payments_links/payments/<int:pk>/send", send)]
