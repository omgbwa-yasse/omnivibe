"""Test helper of the website add-ons: an online site whose home page holds the given blocks."""

from django.test import Client
from django.utils import timezone

from .models import Page, Site
from .services import prepare_page


def online_site(entity, blocks: list[dict], code: str = "web") -> tuple[Site, Client]:
    site = Site.objects.create(entity=entity, code=code, name="Site test", status="online")
    page = Page(entity=entity, site=site, title="Accueil", slug="", blocks=blocks)
    prepare_page(page)
    page.live_blocks, page.live_title, page.status, page.published_at = (
        page.blocks,
        page.title,
        "published",
        timezone.now(),
    )
    page.save()
    Site.objects.filter(pk=site.pk).update(home_page=page)
    site.refresh_from_db()
    return site, Client()


def post(client, site, action: str, data: dict, query: str = ""):
    return client.post(f"/api/v1/s/{site.slug}/_do/{action}?next=/{query}", data, REMOTE_ADDR="10.9.9.9")
