"""Add-ons switched on or off per site: public blocks, forms, order messages, editor library and rights follow it."""

import pytest

from modules.website import addons
from modules.website import blocks as B
from modules.website import services as s
from modules.website.models import Page
from modules.website.testing import online_site, post
from omni.vertical import BusinessRuleError
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db
API = "/api/v1/website"
DONATION = {"type": "donation", "data": {"title": "Soutenez-nous"}}


@pytest.fixture
def w():
    w = world("website")
    w.one, w.web = online_site(w.a, [DONATION], code="un")
    w.two, _client = online_site(w.a, [DONATION], code="deux")
    return w


def switch(w, site, name, enabled, api=None):
    return (api or w.api).post(f"{API}/sites/{site.pk}/addons", {"addon": name, "enabled": enabled}, format="json")


def html(w, site):
    return w.web.get(f"/api/v1/s/{site.slug}/").content.decode()


def test_the_switch_only_changes_the_chosen_site(w):
    assert "Soutenez-nous" in html(w, w.one)                        # never configured: everything is on
    r = switch(w, w.one, "website_payments", False)
    assert r.status_code == 200, r.content
    assert {a["name"]: a["enabled"] for a in r.json()["addons"]}["website_payments"] is False
    assert "Soutenez-nous" not in html(w, w.one) and "Soutenez-nous" in html(w, w.two)
    w.one.refresh_from_db()
    token = s.preview_token(w.one)
    assert "add-on est désactivé" in w.web.get(f"/api/v1/s/{w.one.slug}/?preview={token}").content.decode()
    switch(w, w.one, "website_payments", True)                      # nothing was deleted
    assert "Soutenez-nous" in html(w, w.one)


def test_forms_and_order_messages_are_closed_too(w, monkeypatch):
    def hook(kind, obj, amount, ctx):
        return "Payer maintenant"

    hook.__module__ = "addons.website_payments.services"
    monkeypatch.setattr(B, "ORDER_HOOKS", [hook])
    assert post(w.web, w.one, "pay_order", {"number": "X", "code": "Y"}).status_code == 422
    assert "Payer" in B.after_order("k", None, 1, {"site": w.one})
    switch(w, w.one, "website_payments", False)
    w.one.refresh_from_db()
    assert post(w.web, w.one, "pay_order", {"number": "X", "code": "Y"}).status_code == 404
    assert post(w.web, w.two, "pay_order", {"number": "X", "code": "Y"}).status_code == 422
    assert B.after_order("k", None, 1, {"site": w.one}) == ""


def test_editor_offers_and_accepts_only_what_is_on(w):
    def library(site):
        return {b["type"] for b in w.api.get(f"{API}/blocks?site={site.pk}").json()["blocks"]}

    assert "donation" in library(w.one)
    switch(w, w.one, "website_payments", False)
    assert "donation" not in library(w.one) and "hero" in library(w.one) and "donation" in library(w.two)
    page = Page.objects.get(site=w.one)
    r = w.api.post(f"{API}/pages/{page.pk}/add_block", {"type": "donation"}, format="json")
    assert r.status_code == 422
    # The page still holds its old block: it can be saved, with something else added.
    assert w.api.post(f"{API}/pages/{page.pk}/add_block", {"type": "hero"}, format="json").status_code == 200
    page.refresh_from_db()
    assert w.api.patch(f"{API}/pages/{page.pk}", {"title": "Accueil 2"}, format="json").status_code == 200
    two = {"blocks": [*page.blocks, DONATION]}
    assert w.api.patch(f"{API}/pages/{page.pk}", two, format="json").status_code == 422
    with pytest.raises(BusinessRuleError):
        s.set_blocks(page, w.manager, two)


def test_leads_follow_the_switch_of_the_site(w, monkeypatch):
    from types import SimpleNamespace

    from addons.website_crm import handlers
    from modules.forms.models import Submission

    seen = []
    sub = SimpleNamespace(source="website", linked_ref="", entity_id=w.a.pk)
    monkeypatch.setattr(Submission.objects, "select_related", lambda *a: SimpleNamespace(get=lambda pk: sub))
    monkeypatch.setattr("modules.forms.services.mapped", lambda x: seen.append(1) or (_ for _ in ()).throw(KeyError()))
    addons.set_addon(w.one, "website_crm", False, actor=w.manager)
    w.one.refresh_from_db()
    token = B.current_site.set(w.one)
    handlers.on_received("forms.submission.received", {"id": 1, "target": "crm"})
    B.current_site.reset(token)
    assert not seen
    token = B.current_site.set(w.two)
    with pytest.raises(KeyError):
        handlers.on_received("forms.submission.received", {"id": 1, "target": "crm"})
    B.current_site.reset(token)


def test_entity_switch_wins_and_rights(w):
    from omni.core.activation import forget

    assert switch(w, w.one, "website_payments", False, api=w.api_nobody).status_code in (403, 404)
    assert switch(w, w.one, "website_payments", False, api=w.api_b).status_code == 404
    assert w.api_b.get(f"{API}/blocks?site={w.one.pk}").status_code == 404
    assert switch(w, w.one, "unknown", True).status_code in (400, 422)
    w.one.refresh_from_db()
    assert w.one.enabled_addons is None
    w.a.enabled_modules = ["website"]
    w.a.save(update_fields=["enabled_modules"])
    forget()
    try:
        assert "Soutenez-nous" not in html(w, w.one)
        assert switch(w, w.one, "website_payments", True).status_code in (400, 422)
    finally:
        forget()
