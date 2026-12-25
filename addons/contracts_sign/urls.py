import json

from django.core.exceptions import PermissionDenied, ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.api import _auth

from . import services as s


def _body(request) -> dict:
    try:
        return json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return {}


def _run(fn):
    try:
        return fn()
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
def contract(request, pk: int):
    if denied := _auth(request):
        return denied
    c = s._contract(request.user, pk)
    if c is None:
        return JsonResponse({"message": "Introuvable."}, status=404)
    if request.method == "POST":
        d = _body(request)
        amendment = c.amendments.filter(pk=d.get("amendment_id")).first() if d.get("amendment_id") else None

        def go():
            r = s.start(actor=request.user, contract=c, signers=_signers(d), amendment=amendment)
            return JsonResponse({"id": str(r.pk)}, status=201)

        return _run(go)
    return JsonResponse(
        {
            "id": c.pk,
            "title": c.title,
            "state": c.state,
            "party": c.party.name,
            "signed_on": c.signed_on,
            "default_signers": s.default_signers(c, request.user),
            "amendments": [{"id": a.pk, "date": a.date, "description": a.description} for a in c.amendments.all()],
            **s.status(request.user, c),
        }
    )


urlpatterns = [path("contracts_sign/contracts/<int:pk>", contract)]
