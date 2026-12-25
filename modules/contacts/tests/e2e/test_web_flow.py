"""Web journeys of module 9 (Playwright), against live servers seeded with seed_correspondence_demo.

    OMNI_E2E_URL=http://127.0.0.1:3000 pytest modules/contacts/tests/e2e

Skipped when OMNI_E2E_URL is not set. Re-runnable: created contacts carry a random suffix.
"""
from __future__ import annotations

import os
import re
import uuid

import pytest

BASE = os.environ.get("OMNI_E2E_URL")
PASSWORD = os.environ.get("OMNI_E2E_PASSWORD", "omni-demo")
pytestmark = pytest.mark.skipif(not BASE, reason="OMNI_E2E_URL not set (live servers required)")


@pytest.fixture(scope="module")
def browser():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


def session(browser, username: str):
    page = browser.new_context(viewport={"width": 1366, "height": 900}).new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"{BASE}/contacts")
    page.get_by_label("Identifiant").fill(username)
    page.get_by_label("Mot de passe").fill(PASSWORD)
    page.get_by_role("button", name="Se connecter").click()
    page.wait_for_url(re.compile(r"/contacts$"))
    page.errors = errors  # type: ignore[attr-defined]
    return page


def test_a01_a02_a03_create_with_duplicate_check_then_edit(browser):
    agent = session(browser, "agent")
    agent.get_by_role("link", name="Nouveau").click()
    agent.get_by_label("Nom de l'organisation").fill("ministere de la decentralisation")
    agent.get_by_role("button", name="Enregistrer").click()
    agent.get_by_text("Ces fiches ressemblent à celle que vous créez :").wait_for()
    assert agent.get_by_text("Ministère de la Décentralisation", exact=True).is_visible()

    name = f"Délégation régionale {uuid.uuid4().hex[:5]}"
    agent.get_by_label("Nom de l'organisation").fill(name)
    agent.get_by_label("Ce n'est aucune de ces fiches : créer quand même").check()
    agent.get_by_label("Étiquettes").fill("État, Littoral")
    agent.get_by_role("button", name="Enregistrer").click()
    agent.wait_for_url(re.compile(r"/contacts/[0-9a-f-]{36}$"))
    assert agent.get_by_role("heading", name=name).is_visible()

    agent.get_by_role("link", name="Modifier").click()
    agent.get_by_label("Ville").fill("Douala")
    agent.get_by_role("button", name="Enregistrer").click()
    agent.wait_for_url(re.compile(r"/contacts/[0-9a-f-]{36}$"))
    history = agent.locator("#history").locator("xpath=..").inner_text()
    assert "Création" in history and "Modification" in history and "ville" in history
    assert agent.get_by_text("Aucune action possible pour vous sur cette fiche.").is_visible()  # agent: no archive
    assert agent.errors == []  # type: ignore[attr-defined]


def test_a06_merge_moves_mail_and_a04_a05_archive_restore(browser):
    sg = session(browser, "sg")
    sg.get_by_placeholder("Rechercher un contact").fill("prefecture du wouri")
    sg.keyboard.press("Enter")
    sg.wait_for_url(re.compile(r"q=prefecture"))
    cards = sg.locator("main ul li a")
    if cards.count() < 2:
        pytest.skip("Demo duplicate already merged (run seed_contacts_demo on a fresh database to replay)")
    # Card names start with the icon's label ("Organisation …"); the pattern is case-sensitive.
    sg.get_by_role("link", name=re.compile(r"Préfecture du Wouri")).first.click()
    sg.wait_for_url(re.compile(r"/contacts/[0-9a-f-]{36}$"))
    mails_before = int(sg.locator("#mail-history").locator("xpath=..").locator("span.tabular-nums").inner_text())

    sg.get_by_text("Fusionner une autre fiche dans celle-ci").click()
    sg.get_by_label("Fiche à absorber").select_option(label="PREFECTURE DU WOURI")
    sg.get_by_role("button", name="Fusionner").click()
    sg.get_by_text("Action enregistrée.").wait_for()
    assert "Fusion" in sg.locator("#history").locator("xpath=..").inner_text()
    mails_after = int(sg.locator("#mail-history").locator("xpath=..").locator("span.tabular-nums").inner_text())
    assert mails_after >= mails_before

    sg.goto(f"{BASE}/contacts?state=archived&q=prefecture")
    sg.get_by_role("link", name=re.compile(r"PREFECTURE DU WOURI")).click()
    sg.wait_for_url(re.compile(r"/contacts/[0-9a-f-]{36}$"))
    assert sg.get_by_text(re.compile(r"Cette fiche a été fusionnée dans")).is_visible()

    sg.goto(f"{BASE}/contacts?q=Paul")
    sg.get_by_role("link", name=re.compile(r"Paul Etoundi")).click()
    sg.wait_for_url(re.compile(r"/contacts/[0-9a-f-]{36}$"))
    sg.get_by_role("button", name="Archiver").click()
    sg.get_by_text("Action enregistrée.").wait_for()
    assert sg.get_by_text(re.compile(r"Cette fiche est archivée")).is_visible()
    sg.get_by_role("button", name="Réactiver").click()
    sg.get_by_role("button", name="Archiver").wait_for()
    assert sg.errors == []  # type: ignore[attr-defined]


def test_personal_data_masked_for_the_mayor(browser):
    maire = session(browser, "maire")
    maire.goto(f"{BASE}/contacts?kind=person&q=Marie")
    maire.get_by_role("link", name=re.compile(r"Marie Ngo Bassa")).click()
    maire.wait_for_url(re.compile(r"/contacts/[0-9a-f-]{36}$"))
    assert maire.get_by_text("Coordonnées personnelles réservées aux personnes habilitées.").is_visible()
    assert "marie.ngo@example.cm" not in maire.locator("main").inner_text()
    assert maire.get_by_role("link", name="Modifier").count() == 0

    sg = session(browser, "sg")
    sg.goto(f"{BASE}/contacts?kind=person&q=Marie")
    sg.get_by_role("link", name=re.compile(r"Marie Ngo Bassa")).click()
    sg.wait_for_url(re.compile(r"/contacts/[0-9a-f-]{36}$"))
    assert "marie.ngo@example.cm" in sg.locator("main").inner_text()
