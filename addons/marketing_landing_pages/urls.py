from django.http import HttpResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.sector import module_urls

from . import services as s
from .models import Page

HEADERS = {"Content-Security-Policy": "default-src 'none'; img-src https:; style-src 'unsafe-inline'; form-action 'self'",
           "X-Frame-Options": "DENY"}


def _page(slug):
    return Page.objects.filter(slug=slug, state=Page.State.PUBLISHED).select_related("form", "campaign").first()


def _html(body: str, status: int = 200) -> HttpResponse:
    r = HttpResponse(body, status=status)
    for k, v in HEADERS.items():
        r[k] = v
    return r


def public(request, slug):
    p = _page(slug)
    if p is None:
        return _html("<!DOCTYPE html><p>Page introuvable.</p>", 404)
    s.count_visit(p)
    return _html(s.render(p))


@csrf_exempt
def submit(request, slug):
    p = _page(slug)
    if p is None or request.method != "POST":
        return _html("<!DOCTYPE html><p>Page introuvable.</p>", 404)
    data = {k: v for k, v in request.POST.items()}
    ip = request.META.get("REMOTE_ADDR")
    sub = s.submit(p, data, origin=request.META.get("HTTP_ORIGIN") or request.META.get("HTTP_REFERER", ""), ip=ip)
    if sub.rejected == "contact":
        return _html(s.render(p, error="Indiquez un courriel ou un téléphone."), 400)
    return _html(s.render(p, message=p.thanks))


urlpatterns = [path("lp/<slug:slug>", public), path("lp/<slug:slug>/submit", submit)] + module_urls(
    "omni_marketing_landing_pages", "marketing_landing_pages",
    [(Page, "publish", s.publish), (Page, "unpublish", s.unpublish)])
