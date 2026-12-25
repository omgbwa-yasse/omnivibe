"""API of the add-on documents_sign: requests for staff, public signing page for the signers."""

from __future__ import annotations

import functools
import json

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.http import FileResponse, JsonResponse
from django.urls import path
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from omni.core.permissions import accessible_entities

from . import services as s
from .models import SignatureRequest, Signer

RATE = 40


def _signer(x: Signer, staff: bool) -> dict:
    row = {
        "name": x.name,
        "order": x.order,
        "status": x.status,
        "status_label": str(x.get_status_display()),
        "signed_at": x.signed_at,
        "declined_reason": x.declined_reason,
    }
    if staff:
        row.update(
            {
                "id": x.pk,
                "email": x.email,
                "phone": x.phone,
                "viewed_at": x.viewed_at,
                "ip": x.ip,
                "evidence_sha256": x.evidence_sha256,
                "url": s.web_url(x) if x.status == "pending" else "",
            }
        )
    return row


def _req(r: SignatureRequest) -> dict:
    return {
        "id": str(r.pk),
        "title": r.title,
        "message": r.message,
        "status": r.status,
        "status_label": str(r.get_status_display()),
        "original_name": r.original_name,
        "original_sha256": r.original_sha256,
        "created_at": r.created_at,
        "expires_at": r.expires_at,
        "completed_at": r.completed_at,
        "source_type": r.source_type,
        "source_id": r.source_id,
        "created_by": (r.created_by.get_full_name() or r.created_by.username) if r.created_by else "",
        "has_certificate": bool(r.certificate),
        "signers": [_signer(x, True) for x in r.signers.all()],
    }


def _errors(e: ValidationError, status=400):
    return Response(e.message_dict if hasattr(e, "error_dict") else {"detail": e.messages}, status=status)


# ── Staff ───────────────────────────────────────────────────────────────────────────────────────


@api_view(["GET", "POST"])
@parser_classes([MultiPartParser, FormParser, JSONParser])
def requests_view(request):
    raw = request.data.get("entity") if request.method == "POST" else request.query_params.get("entity")
    try:
        entity_id = int(raw)
    except (TypeError, ValueError):
        return Response({"entity": ["Entité manquante."]}, status=400)
    if not accessible_entities(request.user).filter(pk=entity_id).exists():
        return Response({"detail": "Accès refusé."}, status=403)
    try:
        if request.method == "GET":
            qs = s.visible(request.user, entity_id)
            if request.query_params.get("status"):
                qs = qs.filter(status=request.query_params["status"])
            return Response([_req(r) for r in qs[:200]])
        upload = request.FILES.get("file")
        signers = request.data.get("signers") or "[]"
        signers = json.loads(signers) if isinstance(signers, str) else signers
        if upload is None:
            raise ValidationError({"file": ["Choisissez le PDF à faire signer."]})
        if upload.size > s.MAX_PDF:
            raise ValidationError({"file": ["Le PDF dépasse 20 Mo."]})
        r = s.create(
            actor=request.user,
            entity_id=entity_id,
            title=str(request.data.get("title", "")),
            pdf=upload.read(),
            filename=upload.name,
            signers=signers,
            message=str(request.data.get("message", "")),
        )
    except ValidationError as e:
        return _errors(e)
    except ValueError:
        return Response({"signers": ["Liste des signataires illisible."]}, status=400)
    return Response(_req(r), status=201)


@api_view(["GET"])
def request_detail(request, pk):
    try:
        return Response(_req(s.get(request.user, pk)))
    except ValidationError as e:
        return _errors(e, 404)


@api_view(["POST"])
def request_action(request, pk, action):
    try:
        r = s.get(request.user, pk)
        if action == "cancel":
            return Response(_req(s.cancel(request.user, r)))
        if action == "remind":
            return Response({"reminded": s.remind(request.user, r)})
    except ValidationError as e:
        return _errors(e)
    return Response({"detail": "Action inconnue."}, status=404)


def _file(r: SignatureRequest, which: str, download: bool):
    f = {"original": r.original, "certificate": r.certificate, "proof": r.proof}.get(which)
    if not f:
        return JsonResponse({"message": "Introuvable."}, status=404)
    name = r.original_name if which == "original" else f.name.rsplit("/", 1)[-1]
    kind = "application/zip" if which == "proof" else "application/pdf"
    return FileResponse(f.open("rb"), filename=name, content_type=kind, as_attachment=download or which == "proof")


@api_view(["GET"])
def request_file(request, pk, which):
    try:
        r = s.get(request.user, pk)
    except ValidationError:
        return Response({"detail": "Introuvable."}, status=404)
    return _file(r, which, request.query_params.get("download") == "1")


# ── Signer ──────────────────────────────────────────────────────────────────────────────────────


def _ip(request) -> str:
    fwd = request.META.get("HTTP_X_FORWARDED_FOR", "")
    return (fwd.split(",")[0].strip() if fwd else request.META.get("REMOTE_ADDR", "")) or "?"


def public(fn):
    @csrf_exempt
    @functools.wraps(fn)
    def view(request, *args, **kw):
        key = f"sign:{_ip(request)}:{timezone.now():%Y%m%d%H%M}"
        hits = cache.get_or_set(key, 0, 70)
        if hits >= RATE:
            return JsonResponse({"message": "Trop de requêtes, réessayez dans une minute."}, status=429)
        cache.set(key, hits + 1, 70)
        try:
            return fn(request, *args, **kw)
        except ValidationError as e:
            msgs = e.message_dict if hasattr(e, "error_dict") else {"message": e.messages}
            return JsonResponse(msgs, status=422, json_dumps_params={"ensure_ascii": False})

    return view


def _body(request) -> dict:
    try:
        return json.loads(request.body or b"{}")
    except ValueError:
        return {}


def _public(x: Signer) -> dict:
    r = x.request
    contact = x.email or x.phone
    masked = (contact[:2] + "…" + contact.split("@")[-1]) if "@" in contact else ("…" + contact[-4:])
    return {
        "title": r.title,
        "message": r.message,
        "entity": r.entity.name,
        "status": r.status,
        "status_label": str(r.get_status_display()),
        "expires_at": r.expires_at.isoformat(),
        "me": {**_signer(x, False), "contact": masked},
        "code_needed": s.code_needed(x),
        "signers": [_signer(o, False) for o in r.signers.all()],
        "sha256": r.original_sha256,
        "done": bool(r.certificate),
    }


@public
def sign_view(request, token):
    x = s.by_token(token)
    if request.method == "POST":
        d = _body(request)
        x = s.sign(
            x,
            code=str(d.get("code", "")),
            typed_name=str(d.get("typed_name", "")),
            signature=str(d.get("signature", "")),
            consent=d.get("consent") is True,
            ip=_ip(request),
            user_agent=request.META.get("HTTP_USER_AGENT", ""),
        )
        x.request.refresh_from_db()
    return JsonResponse(_public(x), json_dumps_params={"ensure_ascii": False})


@public
def code_view(request, token):
    if request.method != "POST":
        return JsonResponse({"message": "POST"}, status=405)
    s.send_code(s.by_token(token))
    return JsonResponse({"message": "Code envoyé."})


@public
def decline_view(request, token):
    if request.method != "POST":
        return JsonResponse({"message": "POST"}, status=405)
    x = s.decline(s.by_token(token), reason=str(_body(request).get("reason", "")), ip=_ip(request))
    return JsonResponse(_public(x), json_dumps_params={"ensure_ascii": False})


@public
def signer_file(request, token, which):
    """The signer reads the original, and once everybody signed, the certificate (never the proof of others)."""
    x = s.by_token(token)
    if which not in ("original", "certificate"):
        return JsonResponse({"message": "Introuvable."}, status=404)
    return _file(x.request, which, request.GET.get("download") == "1")


urlpatterns = [
    path("documents_sign/requests", requests_view),
    path("documents_sign/requests/<uuid:pk>", request_detail),
    path("documents_sign/requests/<uuid:pk>/file/<slug:which>", request_file),
    path("documents_sign/requests/<uuid:pk>/<slug:action>", request_action),
    path("sign/<uuid:token>", sign_view),
    path("sign/<uuid:token>/code", code_view),
    path("sign/<uuid:token>/decline", decline_view),
    path("sign/<uuid:token>/file/<slug:which>", signer_file),
]
