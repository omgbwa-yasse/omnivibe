import json

from django.http import HttpResponse, JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.sector import RuleError, module_urls

from . import services as s
from .models import Session, Widget


def _widget(key):
    return Widget.objects.filter(key=key, is_active=True).select_related("channel").first()


def _cors(resp, request, w):
    origin = request.META.get("HTTP_ORIGIN", "")
    if origin and s.allowed(w, origin):
        resp["Access-Control-Allow-Origin"] = origin
        resp["Access-Control-Allow-Headers"] = "Content-Type"
        resp["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
        resp["Vary"] = "Origin"
    return resp


def _guard(request, key):
    w = _widget(key)
    if w is None:
        return None, JsonResponse({"detail": "unknown widget"}, status=404)
    origin = request.META.get("HTTP_ORIGIN", "")
    if origin and not s.allowed(w, origin):
        return None, JsonResponse({"detail": "site not allowed"}, status=403)
    return w, None


def widget_js(request, key):
    w = _widget(key)
    if w is None:
        return HttpResponse("/* unknown widget */", content_type="application/javascript", status=404)
    base = request.build_absolute_uri(f"/api/v1/webchat/{w.key}")
    r = HttpResponse(s.script(w, base), content_type="application/javascript")
    r["Cache-Control"] = "public, max-age=300"
    return r


@csrf_exempt
def start_view(request, key):
    w, err = _guard(request, key)
    if err:
        return err
    if request.method == "OPTIONS":
        return _cors(HttpResponse(status=204), request, w)
    body = json.loads(request.body or b"{}")
    try:
        sess = s.start(w, name=str(body.get("name", "")), email=str(body.get("email", "")),
                       page=str(body.get("page", "")))
    except RuleError as e:
        return _cors(JsonResponse({"detail": str(e)}, status=422), request, w)
    return _cors(JsonResponse({"session": sess.token}, status=201), request, w)


@csrf_exempt
def messages_view(request, key):
    w, err = _guard(request, key)
    if err:
        return err
    if request.method == "OPTIONS":
        return _cors(HttpResponse(status=204), request, w)
    if request.method == "POST":
        body = json.loads(request.body or b"{}")
        sess = Session.objects.filter(widget=w, token=str(body.get("session", ""))).first()
        if sess is None:
            return _cors(JsonResponse({"detail": "unknown session"}, status=404), request, w)
        try:
            s.send(sess, str(body.get("body", "")))
        except RuleError as e:
            return _cors(JsonResponse({"detail": str(e)}, status=422), request, w)
        return _cors(JsonResponse({"ok": True}, status=201), request, w)
    sess = Session.objects.filter(widget=w, token=request.GET.get("session", "")).first()
    if sess is None:
        return _cors(JsonResponse({"results": []}), request, w)
    try:
        after = int(request.GET.get("after") or 0)
    except ValueError:
        after = 0
    return _cors(JsonResponse({"results": s.poll(sess, after)}), request, w)


urlpatterns = [path("webchat/<str:key>/widget.js", widget_js), path("webchat/<str:key>/start", start_view),
               path("webchat/<str:key>/messages", messages_view)] + module_urls(
    "omni_communication_webchat_widget", "communication_webchat_widget", [])
