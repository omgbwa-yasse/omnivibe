"""Smoke test: every block of the website add-ons renders on an empty entity and with its filters."""

import datetime as dt

import pytest
from django.utils import timezone

from modules.website.testing import online_site
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db

D = timezone.localdate() + dt.timedelta(days=3)
BLOCKS = {
    "room_booking": {"arrival": D.isoformat(), "departure": (D + dt.timedelta(days=2)).isoformat(), "guests": 2},
    "car_rental": {"start": f"{D}T09:00", "end": f"{D + dt.timedelta(days=2)}T09:00"},
    "property_listings": {"kind": "sale", "city": "Douala"},
    "job_openings": {},
    "training_sessions": {},
    "membership_join": {},
    "class_schedule": {},
    "travel_packages": {},
    "library_catalog": {"q": "histoire"},
    "support_request": {},
    "donation": {},
    "customer_area": {},
    "cinema_program": {},
    "carousel": {},
    "tag_cloud": {},
    "post_categories": {},
    "component": {},
    "html": {},
    "breadcrumb": {},
    "menu": {},
    "search": {"q": "test"},
    "rss": {},
    "article": {},
    "portfolio": {},
    "events_calendar": {"month": "2027-02"},
    "product_categories": {"category": "x"},
    "library_record": {"record": "1"},
    "library_records": {},
}


@pytest.mark.parametrize("block", list(BLOCKS))
def test_block_renders(block):
    w = world("website")
    from modules.website import blocks as B

    data = {"title": "Bloc"} if "title" in B.TYPES[block].fields else {}
    site, c = online_site(w.a, [{"type": block, "data": data}])
    r = c.get(f"/api/v1/s/{site.slug}/", BLOCKS[block])
    assert r.status_code == 200
    html = r.content.decode()
    assert block in ("breadcrumb", "component", "article", "library_record") or "Bloc" in html
    assert "pas pu être affiché" not in html, html[-600:]


def test_html_block_is_filtered():
    from modules.website.blocks_more import clean_html

    out = clean_html(
        '<p onclick="x()">Bonjour <script>alert(1)</script><a href="javascript:alert(1)">lien</a>'
        '<img src="/a.webp" onerror="x"><iframe src="https://evil.example/"></iframe>'
        '<iframe src="https://www.youtube-nocookie.com/embed/abc"></iframe><b>gras'
    )
    assert "script" not in out and "onclick" not in out and "onerror" not in out and "javascript" not in out
    assert "evil" not in out and "youtube-nocookie" in out and out.endswith("</b></p>")


def test_component_carousel_tags_search_and_rss():
    from modules.website.models import Component, Post, PostTag

    w = world("website")
    site, c = online_site(
        w.a,
        [
            {"type": "component", "data": {"code": "promo"}},
            {"type": "carousel", "data": {"slides": [{"title": "Soldes"}, {"title": "Livraison"}]}},
            {"type": "tag_cloud", "data": {"title": "Étiquettes"}},
            {"type": "search", "data": {}},
        ],
    )
    Component.objects.create(
        entity=w.a,
        site=site,
        code="promo",
        name="Promo",
        blocks=[{"id": "b1", "type": "text", "data": {"body": "Code KOLA15"}}],
    )
    p = Post(
        entity=w.a,
        site=site,
        title="Café de l'Ouest",
        slug="cafe",
        status="published",
        published_at=timezone.now(),
        tags=["Café", "Terroir"],
    )
    from modules.website.services import check_post

    check_post(p)
    p.save()
    assert p.tags == ["cafe", "terroir"] and PostTag.objects.get(entity=w.a, code="cafe").name == "Café"
    html = c.get(f"/api/v1/s/{site.slug}/", {"q": "Ouest"}).content.decode()
    assert "Code KOLA15" in html and "Soldes" in html and "Livraison" in html
    assert "Café" in html and f"/s/{site.slug}/blog/cafe" in html  # tag cloud + search hit
    assert "Café de l" in c.get(f"/api/v1/s/{site.slug}/blog", {"tag": "cafe"}).content.decode()
    rss = c.get(f"/api/v1/s/{site.slug}/blog/rss.xml")
    assert rss["Content-Type"].startswith("application/rss+xml") and b"<item>" in rss.content
