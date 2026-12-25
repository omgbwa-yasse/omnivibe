"""Web journeys of module 10 (Playwright). Live servers seeded with seed_correspondence_demo and
seed_calendar_demo:

    OMNI_E2E_URL=http://127.0.0.1:3000 pytest modules/calendar/tests/e2e

Skipped when OMNI_E2E_URL is not set.
"""
from __future__ import annotations

import datetime as dt
import os
import re
import uuid
from pathlib import Path

import pytest

BASE = os.environ.get("OMNI_E2E_URL")
PASSWORD = os.environ.get("OMNI_E2E_PASSWORD", "omni-demo")
EVENT_URL = re.compile(r"/calendar/[0-9a-f-]{36}$")
pytestmark = pytest.mark.skipif(not BASE, reason="OMNI_E2E_URL not set (live servers required)")


@pytest.fixture(scope="module")
def browser():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


def session(browser, username: str, start: str = "/calendar"):
    page = browser.new_context(viewport={"width": 1400, "height": 1000}, accept_downloads=True).new_page()
    page.set_default_timeout(90_000)  # the dev server compiles a page on its first visit
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"{BASE}{start}")
    page.get_by_label("Identifiant").fill(username)
    page.get_by_label("Mot de passe").fill(PASSWORD)
    page.get_by_role("button", name="Se connecter").click()
    page.wait_for_url(re.compile(re.escape(start.split("?")[0]) + r"(\?.*)?$"))
    page.wait_for_load_state("networkidle")
    page.errors = errors  # type: ignore[attr-defined]
    return page


def test_f02_f03_f04_f06_create_invite_answer_cancel(browser):
    from playwright.sync_api import expect
    day = (dt.date.today() + dt.timedelta(days=20)).isoformat()
    title = f"Comité de suivi {uuid.uuid4().hex[:6]}"
    sg = session(browser, "sg", f"/calendar/new?date={day}&time=10:00")
    sg.get_by_label("Titre").fill(title)
    sg.get_by_label("Heure de fin").fill("09:00")                       # before the start
    sg.get_by_role("button", name="Enregistrer").click()
    expect(sg.get_by_role("alert").first).to_be_visible()
    sg.get_by_label("Heure de fin").fill("11:00")
    sg.get_by_label("Lieu").fill("Salle du SG")
    sg.get_by_label("Awa Nkolo").check()                                # the demo mail clerk (agent)
    sg.get_by_role("button", name="Vérifier les disponibilités").click()
    expect(sg.get_by_role("status")).to_be_visible()
    sg.get_by_role("button", name="Enregistrer").click()
    sg.wait_for_url(EVENT_URL)
    event_url = sg.url
    assert sg.get_by_role("heading", name=title).is_visible()
    assert sg.get_by_text("Invité").first.is_visible()

    agent = session(browser, "agent", f"/calendar?view=list&date={day}&invited=1")
    agent.get_by_role("link", name=title).click()
    agent.wait_for_url(EVENT_URL)
    agent.get_by_role("button", name="Accepter").click()
    expect(agent.get_by_text("Votre réponse : Accepté")).to_be_visible()
    assert agent.get_by_role("button", name="Annuler l'événement…").count() == 0  # not the organizer

    sg.goto(event_url)
    sg.get_by_text("Annuler l'événement…").click()
    sg.get_by_role("button", name="Annuler définitivement").click()
    expect(sg.locator("aside [role=alert]").first).to_be_visible()      # reason required
    sg.get_by_label("Motif de l'annulation").fill("Reporté à janvier")
    sg.get_by_role("button", name="Annuler définitivement").click()
    expect(sg.get_by_text("Annulé : Reporté à janvier")).to_be_visible()
    assert not sg.errors and not agent.errors  # type: ignore[attr-defined]


def test_f07_f09_views_and_private_slot(browser):
    clerk = session(browser, "agent")
    for view in ("day", "week", "month", "list"):
        clerk.goto(f"{BASE}/calendar?view={view}")
        clerk.wait_for_load_state("networkidle")
        assert clerk.get_by_role("heading", level=1).is_visible()
    clerk.goto(f"{BASE}/calendar?view=list&date={dt.date.today().isoformat()}")
    text = clerk.locator("main").inner_text()
    assert "Rendez-vous médical" not in text                              # the mayor's private event (RG13)
    mayor = session(browser, "maire", f"/calendar?view=list&date={dt.date.today().isoformat()}")
    assert "Rendez-vous médical" in mayor.locator("main").inner_text()


def test_f11_ics_and_calendars_and_reports(browser):
    sg = session(browser, "sg", "/calendar?view=list")
    sg.get_by_role("link", name=re.compile("Session du conseil municipal")).first.click()
    sg.wait_for_url(EVENT_URL)
    with sg.expect_download() as dl:
        sg.get_by_role("link", name="Télécharger (.ics)").click()
    content = Path(dl.value.path()).read_text(encoding="utf-8")
    assert content.startswith("BEGIN:VCALENDAR") and "SUMMARY:Session du conseil municipal" in content
    sg.goto(f"{BASE}/calendar/calendars")
    assert sg.get_by_role("cell", name="Agenda — Service technique").is_visible()
    sg.goto(f"{BASE}/calendar/reports")
    assert sg.get_by_text("R01 — Activité des calendriers").is_visible()
    sg.goto(f"{BASE}/settings/calendar")
    sg.wait_for_load_state("networkidle")
    assert sg.get_by_text("Module configuré.").is_visible()
    assert not sg.errors  # type: ignore[attr-defined]
