"""Drop-down menu, footer columns and site-wide announcement of the public sites (module 130)."""
from __future__ import annotations

import pytest

from modules.website.models import Component, MenuItem
from modules.website.testing import online_site
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db


def test_sub_items_make_a_dropdown_and_footer_columns_and_the_announcement_shows():
    w = world("website")
    site, client = online_site(w.a, [{"type": "text", "data": {"body": "Bonjour"}}])
    shop = MenuItem.objects.create(entity=w.a, site=site, location="header", label="Boutique", url="/b")
    MenuItem.objects.create(entity=w.a, site=site, location="header", label="Bibles", url="/b?c=1", parent=shop)
    aide = MenuItem.objects.create(entity=w.a, site=site, location="footer", label="Aide", url="/aide")
    MenuItem.objects.create(entity=w.a, site=site, location="footer", label="Retours", url="/r", parent=aide)
    Component.objects.create(entity=w.a, site=site, code="annonce", name="Annonce",
                             blocks=[{"type": "text", "data": {"body": "Livraison offerte dès 35 €"}}])
    html = client.get(f"/api/v1/s/{site.slug}/").content.decode()
    assert '<li class="has-sub"><a href="/b">Boutique</a><ul class="sub"><li><a href="/b?c=1">Bibles</a>' in html
    assert '<div class="foot-col"><strong>Aide</strong><ul><li><a href="/r">Retours</a>' in html
    assert html.index('class="announce"') < html.index('<header class="site"') and "dès 35 €" in html
