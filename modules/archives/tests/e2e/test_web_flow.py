"""Web journeys of module 14 and of the add-on correspondence_documents (Playwright).

Live servers seeded with seed_correspondence_demo, seed_tasks_demo and seed_archives_demo:

    OMNI_E2E_URL=http://127.0.0.1:3000 pytest modules/archives/tests/e2e

Skipped when OMNI_E2E_URL is not set.
"""
from __future__ import annotations

import os
import re
import tempfile
import uuid
from pathlib import Path

import pytest

BASE = os.environ.get("OMNI_E2E_URL")
PASSWORD = os.environ.get("OMNI_E2E_PASSWORD", "omni-demo")
DOC_URL = re.compile(r"/archives/[0-9a-f-]{36}$")
PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
pytestmark = pytest.mark.skipif(not BASE, reason="OMNI_E2E_URL not set (live servers required)")


@pytest.fixture(scope="module")
def browser():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture(scope="module")
def files():
    folder = Path(tempfile.mkdtemp())
    (folder / "rapport.pdf").write_bytes(PDF)
    (folder / "virus.pdf").write_bytes(b"MZ\x90\x00 this is an executable")
    return folder


def session(browser, username: str, start: str = "/archives"):
    page = browser.new_context(viewport={"width": 1366, "height": 900}, accept_downloads=True).new_page()
    page.set_default_timeout(60_000)  # the dev server compiles a page on its first visit
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"{BASE}{start}")
    page.get_by_label("Identifiant").fill(username)
    page.get_by_label("Mot de passe").fill(PASSWORD)
    page.get_by_role("button", name="Se connecter").click()
    page.wait_for_url(re.compile(re.escape(start) + r"$"))
    page.wait_for_load_state("networkidle")
    page.errors = errors  # type: ignore[attr-defined]
    return page


def test_a01_a02_plan_and_checklist(browser):
    sg = session(browser, "sg", "/archives/plan")
    assert sg.get_by_text("Configuration complète").is_visible()
    assert sg.get_by_role("cell", name="Courrier", exact=True).is_visible()
    agent = session(browser, "agent", "/archives/plan")
    assert agent.get_by_text("Votre poste ne permet pas de modifier le plan de classement.").is_visible()


def test_a03_a07_file_download_journal_and_rejected_file(browser, files):
    title = f"Rapport d'activité {uuid.uuid4().hex[:5]}"
    agent = session(browser, "agent")
    agent.get_by_role("link", name="Déposer un document").click()
    agent.wait_for_url(re.compile(r"/archives/new$"))
    agent.wait_for_load_state("networkidle")  # let React hydrate the form before submitting
    agent.get_by_label("Titre").fill(title)
    agent.get_by_label("Rubrique").select_option(label="4 — Services techniques")
    agent.get_by_label("Fichier").set_input_files(str(files / "virus.pdf"))
    agent.get_by_role("button", name="Déposer").click()
    agent.get_by_text("Ce type de fichier n'est pas accepté").wait_for()      # content checked, not the name

    agent.get_by_label("Fichier").set_input_files(str(files / "rapport.pdf"))
    agent.get_by_role("button", name="Déposer").click()
    agent.wait_for_url(DOC_URL)
    assert agent.get_by_role("heading", name=title).is_visible()
    assert agent.get_by_text(re.compile(r"SHA-256 [0-9a-f]{64}")).is_visible()

    with agent.expect_download() as info:
        agent.get_by_role("link", name="Télécharger").first.click()
    assert Path(info.value.path()).read_bytes() == PDF
    agent.reload()
    assert "Téléchargement" in agent.locator("#history").locator("xpath=..").inner_text()  # journaled
    assert agent.errors == []  # type: ignore[attr-defined]


def test_addon_attach_scan_to_a_mail(browser, files):
    sg = session(browser, "sg", "/mail")
    sg.goto(f"{BASE}/mail?view=all")
    sg.locator("tbody tr a").first.click()
    sg.wait_for_url(re.compile(r"/mail/[0-9a-f-]{36}$"))
    sg.wait_for_load_state("networkidle")
    section = sg.locator("section", has=sg.get_by_role("heading", name="Pièces jointes"))
    before = section.locator("li").count()
    section.get_by_label("Fichier").set_input_files(str(files / "rapport.pdf"))
    section.get_by_role("button", name="Joindre").click()
    section.get_by_text("Action enregistrée.").wait_for()
    assert section.locator("li").count() == before + 1
    section.locator("li a[href^='/archives/']").last.click()                  # opens the archive record
    sg.wait_for_url(DOC_URL)
    origin = sg.get_by_role("link", name=re.compile(r"(IN|OUT)-\d{4}-\d{5}"))  # “Origine”: back to the mail
    assert origin.is_visible() and "/mail/" in (origin.get_attribute("href") or "")


def test_a09_destroy_due_document(browser):
    sg = session(browser, "sg")
    sg.goto(f"{BASE}/archives?view=due")
    link = sg.get_by_role("link", name="Correspondances diverses 2019")
    if link.count() == 0:
        pytest.skip("Demo document already destroyed (re-run seed_archives_demo on fresh data)")
    link.click()
    sg.wait_for_url(DOC_URL)
    sg.wait_for_load_state("networkidle")
    sg.locator("summary", has_text="Détruire").click()
    sg.get_by_role("button", name="Détruire définitivement").click()
    assert "Corrigez" in sg.locator("aside [role=alert]").first.inner_text()      # reason required
    sg.get_by_label("Motif ou référence du bordereau").fill("Bordereau d'élimination n° 1/2026")
    sg.get_by_role("button", name="Détruire définitivement").click()
    from playwright.sync_api import expect
    expect(sg.locator('[aria-current="step"]')).to_have_text("Détruit")
    assert sg.get_by_text("Fichier détruit").is_visible()
    assert sg.get_by_text(re.compile(r"SHA-256 [0-9a-f]{64}")).is_visible()      # proof kept


def test_served_modules_have_no_coming_soon(browser):
    sg = session(browser, "sg", "/")
    apps = sg.locator("main ul li a").all_inner_texts()
    assert not any("Bientôt" in a for a in apps)
    for name in ("Correspondances", "Contacts", "Tâches", "Archivage"):
        assert any(name in a for a in apps), (name, apps)
    nav = sg.get_by_role("navigation", name="Navigation principale").first.inner_text()
    for name in ("Assistant", "Studio"):
        assert name in nav, (name, nav)


def test_storage_page_refuses_unreachable_provider(browser):
    sg = session(browser, "sg", "/archives/plan")
    sg.get_by_role("link", name="Stockage des fichiers").click()
    sg.wait_for_url(re.compile(r"/archives/storage$"))
    sg.wait_for_load_state("networkidle")
    assert sg.get_by_text("Disque local du serveur").first.is_visible()
    sg.get_by_role("combobox", name="Fournisseur").select_option("webdav")
    sg.get_by_label("URL du serveur WebDAV").fill("http://127.0.0.1:9/dav")
    sg.get_by_label("Nom d'utilisateur").fill("omni")
    sg.locator("input[name=sec_password]").fill("not-a-real-password")
    sg.get_by_role("button", name="Enregistrer et tester").click()
    from playwright.sync_api import expect
    expect(sg.locator("form [role=alert]").first).to_contain_text("Échec du test de connexion")
    sg.reload()
    assert sg.get_by_text("Disque local du serveur").first.is_visible()        # still local
    assert "not-a-real-password" not in sg.content()                            # secret never sent back
    assert not sg.errors  # type: ignore[attr-defined]
    agent = session(browser, "agent", "/archives/storage")
    assert agent.get_by_text("Votre poste ne permet pas de modifier le stockage.").is_visible() or \
        agent.get_by_text("droit").first.is_visible()


def test_a08_disposal_list_pdf(browser):
    sg = session(browser, "sg")
    sg.goto(f"{BASE}/archives?view=due")
    with sg.expect_download() as dl:
        sg.get_by_role("link", name="Bordereau d'élimination (PDF)").click()
    download = dl.value
    assert re.fullmatch(r"BE-\d+-\d{8}\.pdf", download.suggested_filename)
    assert Path(download.path()).read_bytes().startswith(b"%PDF-")
