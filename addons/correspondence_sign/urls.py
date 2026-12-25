import json

from django.core.exceptions import PermissionDenied, ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.api import _auth

from . import services as s


def _signers(d: dict):
    """A list of signers, or one typed in a form (signer_name, signer_email)."""
    if d.get("signers"):
        return d["signers"]
    if str(d.get("signer_email") or "").strip():
        return [
            {"name": str(d.get("signer_name") or d["signer_email"]).strip(), "email": str(d["signer_email"]).strip()}
        ]
    return None


@csrf_exempt
def mail(request, pk):
    if denied := _auth(request):
        return denied
    m = s.mail(request.user, pk)
    if m is None:
        return JsonResponse({"message": "Introuvable."}, status=404)
    if request.method == "POST":
        try:
            d = json.loads(request.body or b"{}")
            r = s.start(actor=request.user, mail=m, signers=_signers(d))
        except ValidationError as e:
            return JsonResponse(
                {
                    "message": "Corrigez les champs signalés.",
                    "errors": e.message_dict if hasattr(e, "error_dict") else {"__all__": e.messages},
                },
                status=422,
            )
        except PermissionDenied:
            return JsonResponse({"message": "Action non autorisée."}, status=403)
        return JsonResponse({"id": str(r.pk)}, status=201)
    me = request.user
    return JsonResponse(
        {
            "id": str(m.pk),
            "number": m.number,
            "subject": m.subject,
            "direction": m.direction,
            "default_signers": [
                {"name": me.get_full_name() or me.get_username(), "email": me.email or "", "phone": ""}
            ],
            "requests": s.status(m),
        }
    )


urlpatterns = [path("correspondence_sign/mails/<uuid:pk>", mail)]
