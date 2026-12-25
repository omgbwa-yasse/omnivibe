"""Browser journeys of the core modules (1 organizations, 2 users, 3 registry, 6 audit).

Run against live servers (API on :8000, web on :3000) and the demo data:

    python manage.py seed_correspondence_demo
    OMNI_E2E=1 pytest tests/e2e

Skipped otherwise. OMNI_WEB_URL, OMNI_E2E_USER and OMNI_E2E_PASSWORD override the defaults.
"""
from __future__ import annotations

import re
import uuid

from tests.e2e.conftest import SKIP, WEB, _visit

pytestmark = SKIP


def test_organization_page_creates_a_unit(page):
    _visit(page, "/organization")
    name = f"Unite E2E {uuid.uuid4().hex[:6]}"
    form = page.locator("form", has=page.locator("input[name=name]")).first
    form.locator("input[name=name]").fill(name)
    form.locator("button[type=submit]").click()
    from playwright.sync_api import expect
    expect(page.get_by_role("heading", name=name)).to_be_visible()


def test_users_pages(page):
    _visit(page, "/users")
    assert page.locator("table, ul").first.is_visible()
    link = page.locator("a[href^='/users/']").filter(has_not_text=re.compile("droits|rights", re.I)).first
    if link.count():
        href = link.get_attribute("href")
        if href and re.fullmatch(r"/users/\d+", href):
            _visit(page, href)
    _visit(page, "/users/rights")


def test_audit_page_and_export(page):
    _visit(page, "/audit")
    resp = page.request.get(f"{WEB}/audit/export")
    assert resp.status == 200 and "text/csv" in resp.headers.get("content-type", "")


def test_module_sheet(page):
    _visit(page, "/modules")
    _visit(page, "/modules/organizations")
    assert page.get_by_text(re.compile("organi", re.I)).first.is_visible()
