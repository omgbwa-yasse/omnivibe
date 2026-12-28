"""Module 130 Site web: starter site, block editing with revisions, publish, preview, public pages, forms."""

import pytest
from django.core.exceptions import ValidationError
from django.test import Client

from modules.website import services as s
from modules.website.models import MenuItem, Page, PageView, Post, Redirect, Site, Theme
from modules.website.workflows import page_flow, post_flow, site_flow
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, world


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("website")
    w.site = Site.objects.create(
        entity=w.a,
        code="main",
        name="Boulangerie Awa",
        tagline="Pain chaud",
        theme=Theme.objects.get(entity=w.a, code="classique"),
    )
    return w


def test_contract_defaults(w):
    assert_contract("website")
    assert_defaults_idempotent("website", w.a)


def test_f01_starter_and_online(w):
    with pytest.raises(ValidationError, match="RG05"):
        site_flow.run(w.site, "go_online", actor=w.manager)
    out = s.create_starter(w.site, w.manager)
    assert len(out["pages"]) == 3  # noqa and s.create_starter(w.site, w.manager)["pages"] == []
    w.site.refresh_from_db()
    assert w.site.home_page and MenuItem.objects.filter(site=w.site).count() == 3
    site_flow.run(w.site, "go_online", actor=w.manager)
    html = Client().get(f"/api/v1/s/{w.site.slug}/").content.decode()
    assert "Boulangerie Awa" in html and "Pain chaud" in html and "<script" not in html
    assert PageView.objects.get(site=w.site, path="/").views == 1


def test_f05_block_edits_revisions_undo(w):
    s.create_starter(w.site, w.manager)
    page = Page.objects.get(site=w.site, path="")
    n = len(page.blocks)
    out = s.add_block(
        page,
        w.manager,
        {
            "type": "faq",
            "data": {
                "title": "Questions",
                "items": [{"question": "Livrez-vous ?", "answer": "Oui, **gratuitement**."}],
            },
            "position": 1,
        },
    )
    page.refresh_from_db()
    assert len(page.blocks) == n + 1 and page.blocks[1]["id"] == out["block_id"]
    s.update_block(page, w.manager, {"block": out["block_id"], "data": '{"title": "FAQ"}', "by_ai": True})
    page.refresh_from_db()
    assert page.blocks[1]["data"]["title"] == "FAQ" and page.blocks[1]["data"]["items"]
    assert page.revisions.first().by_ai
    s.move_block(page, w.manager, {"block": out["block_id"], "direction": "up"})
    page.refresh_from_db()
    assert page.blocks[0]["type"] == "faq"
    s.undo(page, w.manager, {})
    page.refresh_from_db()
    assert page.blocks[1]["type"] == "faq"
    # live version unchanged until published
    assert all(b["type"] != "faq" for b in page.live_blocks)
    page_flow.run(page, "publish", actor=w.manager)
    page.refresh_from_db()
    assert any(b["type"] == "faq" for b in page.live_blocks)


def test_rg04_block_validation(w):
    s.create_starter(w.site, w.manager)
    page = Page.objects.get(site=w.site, path="")
    with pytest.raises(ValidationError, match="Unknown block type"):
        s.add_block(page, w.manager, {"type": "script"})
    with pytest.raises(ValidationError, match="unknown field"):
        s.add_block(page, w.manager, {"type": "text", "data": {"html": "<b>x</b>"}})
    with pytest.raises(ValidationError, match="RG04"):
        s.add_block(page, w.manager, {"type": "image", "data": {"image": "javascript:alert(1)"}})
    s.add_block(page, w.manager, {"type": "text", "data": {"body": "<script>x</script> [ok](https://a.cm)"}})
    page_flow.run(page, "publish", actor=w.manager)
    site_flow.run(w.site, "go_online", actor=w.manager)
    html = Client().get(f"/api/v1/s/{w.site.slug}/").content.decode()
    assert "&lt;script&gt;" in html and '<a href="https://a.cm">ok</a>' in html


def test_rg02_preview_shows_draft_only_with_token(w):
    s.create_starter(w.site, w.manager)
    site_flow.run(w.site, "go_online", actor=w.manager)
    page = Page.objects.get(site=w.site, path="")
    s.add_block(page, w.manager, {"type": "text", "data": {"title": "Nouveauté secrète"}})
    c = Client()
    assert "Nouveauté secrète" not in c.get(f"/api/v1/s/{w.site.slug}/").content.decode()
    token = s.preview_link(w.site)["token"]
    assert "Nouveauté secrète" in c.get(f"/api/v1/s/{w.site.slug}/?preview={token}").content.decode()
    assert "Nouveauté secrète" not in c.get(f"/api/v1/s/{w.site.slug}/?preview=faux").content.decode()


def test_paths_blog_redirects_offline(w):
    s.create_starter(w.site, w.manager)
    site_flow.run(w.site, "go_online", actor=w.manager)
    about = Page.objects.get(site=w.site, path="a-propos")
    child = Page(entity=w.a, site=w.site, parent=about, title="Notre équipe", blocks=[])
    s.prepare_page(child)
    child.save()
    assert child.path == "a-propos/notre-equipe"
    dup = Page(entity=w.a, site=w.site, title="Contact bis", slug="contact")
    with pytest.raises(ValidationError, match="RG01"):
        s.prepare_page(dup)
    post = Post.objects.create(entity=w.a, site=w.site, title="Nos galettes des rois", excerpt="Dès janvier")
    s.check_post(post)
    post.save()
    post_flow.run(post, "publish", actor=w.manager)
    c = Client()
    assert "Nos galettes" in c.get(f"/api/v1/s/{w.site.slug}/blog").content.decode()
    assert c.get(f"/api/v1/s/{w.site.slug}/blog/{post.slug}").status_code == 200
    Redirect.objects.create(entity=w.a, site=w.site, source="/ancien", target="/contact")
    r = c.get(f"/api/v1/s/{w.site.slug}/ancien")
    assert r.status_code == 301 and r["Location"].endswith("/contact")
    assert c.get(f"/api/v1/s/{w.site.slug}/inconnue").status_code == 404
    assert "sitemap" in c.get(f"/api/v1/s/{w.site.slug}/robots.txt").content.decode()
    site_flow.run(w.site, "go_offline", actor=w.manager, data={"reason": "travaux"})
    assert c.get(f"/api/v1/s/{w.site.slug}/").status_code == 503


def test_rg07_theme_css_filtered(w):
    t = Theme(entity=w.a, code="x", name="X", custom_css="body{background:url(https://evil)}")
    with pytest.raises(ValidationError, match="RG07"):
        s.check_theme(t)


def test_api_actions_and_isolation(w):
    s.create_starter(w.site, w.manager)
    page = Page.objects.get(site=w.site, path="")
    r = w.api.post(f"/api/v1/website/pages/{page.pk}/add_block", {"type": "cta"}, format="json")
    assert r.status_code == 200, r.content
    r = w.api.post(f"/api/v1/website/pages/{page.pk}/outline", {}, format="json")
    assert r.status_code == 200, r.content
    r = w.api_b.post(f"/api/v1/website/pages/{page.pk}/add_block", {"type": "cta"}, format="json")
    assert r.status_code in (403, 404)
