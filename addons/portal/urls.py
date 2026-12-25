"""Public API of the portal. The browser sends the session key in the X-Portal-Session header."""
from __future__ import annotations

import functools
import json
import mimetypes

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.http import FileResponse, JsonResponse
from django.urls import path
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from . import services as s

RATE = 60          # calls per IP and minute


def _ip(request) -> str:
    fwd = request.META.get("HTTP_X_FORWARDED_FOR", "")
    return (fwd.split(",")[0].strip() if fwd else request.META.get("REMOTE_ADDR", "")) or "?"


def _body(request) -> dict:
    try:
        return json.loads(request.body or b"{}")
    except ValueError:
        return {}


def _json(data, status=200):
    return JsonResponse(data, status=status, json_dumps_params={"ensure_ascii": False})


def public(fn=None, *, signed_in=False):
    def deco(fn):
        @csrf_exempt
        @functools.wraps(fn)
        def view(request, entity, *args, **kw):
            key = f"portal:{_ip(request)}:{timezone.now():%Y%m%d%H%M}"
            hits = cache.get_or_set(key, 0, 70)
            if hits >= RATE:
                return _json({"message": "Trop de requêtes, réessayez dans une minute."}, 429)
            cache.set(key, hits + 1, 70)
            if signed_in:
                sess = s.session(request.headers.get("X-Portal-Session", ""), entity)
                if sess is None:
                    return _json({"message": "Connexion expirée."}, 401)
                kw["sess"] = sess
            try:
                return fn(request, entity, *args, **kw)
            except ValidationError as e:
                msgs = e.message_dict if hasattr(e, "error_dict") else {"message": e.messages}
                return _json(msgs, 422)
        return view
    return deco(fn) if fn else deco


@public
def info(request, entity):
    """Name of the organisation on the sign-in page; 404 when the portal is closed."""
    try:
        e = s._entity(entity)
    except ValidationError:
        return _json({"message": "Portail indisponible."}, 404)
    return _json({"name": e.name, "welcome": str(s.conf("welcome", e.pk) or "")})


@public
def code(request, entity):
    if request.method != "POST":
        return _json({"message": "POST"}, 405)
    s.request_code(entity_id=entity, ident=str(_body(request).get("ident", "")))
    return _json({"message": "Si ces coordonnées sont connues, un code vient de vous être envoyé."})


@public
def login(request, entity):
    if request.method != "POST":
        return _json({"message": "POST"}, 405)
    data = _body(request)
    key = s.verify(entity_id=entity, ident=str(data.get("ident", "")), code=str(data.get("code", "")),
                   ip=_ip(request))
    return _json({"session": key})


@public(signed_in=True)
def me(request, entity, sess):
    if request.method == "DELETE":
        s.logout(request.headers.get("X-Portal-Session", ""))
        return _json({"ok": True})
    return _json(s.overview(sess.contact))


@public(signed_in=True)
def pay(request, entity, sess, payment, kind="omni_payments.payment"):
    if request.method != "POST":
        return _json({"message": "POST"}, 405)
    return _json({"url": s.pay(sess.contact, payment, kind)})


@public(signed_in=True)
def form(request, entity, sess, form_id):
    if request.method != "POST":
        return _json({"message": "POST"}, 405)
    from .forms import submit
    return _json({"message": submit(form_id, sess.contact, _body(request))})


@public(signed_in=True)
def file(request, entity, sess, kind, pk, field):
    obj = s.owned(sess.contact, kind, pk)
    f = next((x for x in obj._meta.concrete_fields if x.name == field), None)
    value = getattr(obj, field, None) if f is not None and hasattr(f, "upload_to") else None
    if not value or s.HIDDEN_FIELDS.search(field):
        return _json({"message": "Introuvable."}, 404)
    name = value.name.rsplit("/", 1)[-1]
    kind_ = mimetypes.guess_type(name)[0] or "application/octet-stream"
    return FileResponse(value.open("rb"), filename=name, content_type=kind_,
                        as_attachment=request.GET.get("download") == "1")


# ── Public booking / sale pages (no sign-in) ───────────────────────────────────────────────────

def _order(od) -> dict:
    return {"token": str(od.token), "status": od.status, "status_label": od.get_status_display(),
            "title": od.title, "quantity": od.quantity, "amount": str(od.amount), "currency": od.entity.currency,
            "entity": od.entity.name, "records": od.records, "message": od.message,
            "expires_at": od.expires_at.isoformat(), "offer": od.offer}


@public
def shop(request, entity, offer_id):
    from . import shop as sh
    if request.method == "POST":
        data = _body(request)
        od = sh.order(entity, offer_id, str(data.get("item", "")), data)
        return _json(_order(od), 201)
    return _json(sh.describe(entity, offer_id, request.GET.dict()))


@public
def shop_options(request, entity, offer_id, item, field_name):
    from . import shop as sh
    return _json({"options": sh.options(entity, offer_id, item, field_name, request.GET.dict())})


@public
def order_view(request, entity, token):
    from . import shop as sh
    od = sh.by_token(token)
    if od.entity_id != entity:
        return _json({"message": "Commande inconnue."}, 404)
    if request.method == "POST":                     # start the payment
        if od.status not in ("pending",):
            return _json({"message": "Cette commande n'attend plus de paiement."}, 422)
        return _json({"url": sh.pay_url(od)})
    return _json(_order(od))


urlpatterns = [
    path("client_portal/<int:entity>/shop/<slug:offer_id>", shop),
    path("client_portal/<int:entity>/shop/<slug:offer_id>/<str:item>/options/<slug:field_name>", shop_options),
    path("client_portal/<int:entity>/order/<uuid:token>", order_view),
    path("client_portal/<int:entity>", info),
    path("client_portal/<int:entity>/code", code),
    path("client_portal/<int:entity>/login", login),
    path("client_portal/<int:entity>/me", me),
    path("client_portal/<int:entity>/pay/<str:payment>", pay),
    path("client_portal/<int:entity>/pay/<str:kind>/<str:payment>", pay),
    path("client_portal/<int:entity>/form/<slug:form_id>", form),
    path("client_portal/<int:entity>/file/<str:kind>/<str:pk>/<str:field>", file),
]
