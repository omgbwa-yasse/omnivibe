"""Shared setup of the browser journeys: live servers, OMNI_E2E=1, a signed-in page."""
from __future__ import annotations

import os

import pytest

SKIP = pytest.mark.skipif(os.environ.get("OMNI_E2E") != "1", reason="set OMNI_E2E=1 with live servers")

WEB = os.environ.get("OMNI_WEB_URL", "http://localhost:3000")
USER = os.environ.get("OMNI_E2E_USER", "admin")
PASSWORD = os.environ.get("OMNI_E2E_PASSWORD", "omni-demo")


@pytest.fixture(scope="module")
def page():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(locale="fr-FR")
        p = ctx.new_page()
        p.set_default_timeout(60_000)      # first compilation of a page by `next dev` is slow
        errors: list[str] = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.goto(f"{WEB}/login")
        p.fill("input[name=username]", USER)
        p.fill("input[name=password]", PASSWORD)
        p.locator("form button[type=submit]").first.click()
        p.wait_for_url(lambda url: "/login" not in url)
        p.errors = errors                  # type: ignore[attr-defined]
        yield p
        browser.close()


def _visit(page, path: str) -> None:
    resp = page.goto(f"{WEB}{path}")
    assert resp is not None and resp.status < 400, f"{path} → {resp and resp.status}"
    page.wait_for_load_state("networkidle")
    body = page.locator("body").inner_text()
    assert "Application error" not in body and "Unhandled Runtime Error" not in body, path
    assert not page.errors, page.errors    # type: ignore[attr-defined]


