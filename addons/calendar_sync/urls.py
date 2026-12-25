"""API of the add-on calendar_sync."""
from __future__ import annotations

from django.http import HttpResponse, HttpResponseRedirect
from django.urls import path
from django.views.decorators.csrf import csrf_exempt
from rest_framework.response import Response

from addons.connectors.urls import entity_of, guard

from . import services as s


@guard(["GET"])
def overview(request):
    return Response(s.overview(request.user, entity_of(request)))


@guard(["POST"])
def connect(request):
    return Response(s.connect(request.user, entity_of(request)))


@guard(["POST"])
def disconnect(request):
    s.disconnect(request.user, entity_of(request))
    return Response({"ok": True})


@guard(["POST"])
def sync(request):
    return Response(s.sync_mine(request.user, entity_of(request)))


@guard(["POST"])
def new_feed(request):
    s.new_feed(request.user, entity_of(request))
    return Response({"ok": True})


@guard(["POST"])
def demo(request):
    s.demo_add(request.user, entity_of(request), request.data)
    return Response({"ok": True})


@csrf_exempt
def oauth_callback(request, provider):
    """The provider sends the user's browser back here after the consent."""
    target = f"{s.web_url()}/calendar/sync"
    if request.GET.get("error") or not request.GET.get("code"):
        return HttpResponseRedirect(f"{target}?error=refus")
    try:
        s.oauth_callback(provider, request.GET["code"], request.GET.get("state", ""))
    except Exception:
        return HttpResponseRedirect(f"{target}?error=autorisation")
    return HttpResponseRedirect(f"{target}?connected=1")


def feed(request, token):
    try:
        body = s.feed_ics(token)
    except Exception:
        return HttpResponse("Not found", status=404)
    r = HttpResponse(body, content_type="text/calendar; charset=utf-8")
    r["Cache-Control"] = "private, max-age=300"
    return r


urlpatterns = [
    path("calendar_sync/overview", overview),
    path("calendar_sync/connect", connect),
    path("calendar_sync/disconnect", disconnect),
    path("calendar_sync/sync", sync),
    path("calendar_sync/feed/new", new_feed),
    path("calendar_sync/demo", demo),
    path("calendar_sync/oauth/<slug:provider>/callback", oauth_callback),
    path("calendar_sync/feed/<uuid:token>.ics", feed),
]
