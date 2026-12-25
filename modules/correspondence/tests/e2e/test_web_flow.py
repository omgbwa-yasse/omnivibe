"""Web journeys of module 116 (Playwright), one per main process of docs/04-activites.md.

Runs against live servers seeded with `seed_correspondence_demo`:

    OMNI_E2E_URL=http://127.0.0.1:3000 pytest modules/correspondence/tests/e2e

Skipped when OMNI_E2E_URL is not set, so the unit suite stays self-contained.
"""
from __future__ import annotations

import os
import re
import uuid

import pytest

BASE = os.environ.get("OMNI_E2E_URL")
PASSWORD = os.environ.get("OMNI_E2E_PASSWORD", "omni-demo")
SHOTS = os.environ.get("OMNI_E2E_SHOTS")  # optional folder for screenshots

pytestmark = pytest.mark.skipif(not BASE, reason="OMNI_E2E_URL not set (live servers required)")


@pytest.fixture(scope="module")
def browser():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


def session(browser, username: str, **ctx):
    """A fresh browser context signed in as `username` (French interface by default)."""
    context = browser.new_context(**{"viewport": {"width": 1366, "height": 900}, **ctx})
    page = context.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"{BASE}/mail")
    assert "/login" in page.url
    page.get_by_label("Identifiant").fill(username)
    page.get_by_label("Mot de passe").fill(PASSWORD)
    page.get_by_role("button", name="Se connecter").click()
    page.wait_for_url(re.compile(r"/mail$"))
    page.errors = errors  # type: ignore[attr-defined]
    return page


def shot(page, name: str) -> None:
    if SHOTS:
        page.screenshot(path=os.path.join(SHOTS, f"{name}.png"), full_page=True)


def test_p1_incoming_mail_full_cycle(browser):
    """P1: A01 register (agent) → A03 assign (SG) → A06 start, A07 answer, A08 close (head of unit)."""
    subject = f"Demande de rapport trimestriel {uuid.uuid4().hex[:6]}"

    agent = session(browser, "agent")
    agent.get_by_role("link", name="Enregistrer un courrier").first.click()
    agent.get_by_role("button", name="Enregistrer").click()  # empty: field errors in French
    assert agent.locator("form [role=alert]").inner_text().startswith("Corrigez")
    agent.get_by_label("Correspondant").select_option(label="Préfecture du Wouri")
    agent.get_by_label("Objet").fill(subject)
    agent.get_by_label("Priorité").select_option("urgent")
    agent.get_by_role("button", name="Enregistrer").click()
    agent.wait_for_url(re.compile(r"/mail/[0-9a-f-]{36}\?registered=1"))
    number = re.search(r"(IN-\d{4}-\d{5})", agent.get_by_role("status").first.inner_text()).group(1)
    mail_url = agent.url.split("?")[0]
    assert agent.get_by_text("Aucune action possible pour vous sur ce courrier.").is_visible()  # agent cannot assign
    shot(agent, "1-registered-agent")

    sg = session(browser, "sg")
    sg.goto(mail_url)
    sg.get_by_label("Unité").select_option(label="Service technique")
    sg.get_by_role("button", name="Imputer").click()
    sg.get_by_text("Action enregistrée.").wait_for()
    assert sg.locator('[aria-current="step"]').inner_text() == "Imputé"

    tech = session(browser, "technique")
    tech.goto(mail_url)
    tech.get_by_role("button", name="Prendre en charge").click()
    tech.get_by_text("Action enregistrée.").wait_for()
    assert tech.locator('[aria-current="step"]').inner_text() == "En cours"
    tech.get_by_role("link", name="Répondre").click()
    assert tech.get_by_label("Objet").input_value() == f"Re : {subject}"
    tech.get_by_role("button", name="Enregistrer").click()
    tech.wait_for_url(re.compile(r"\?registered=1"))
    assert "OUT-" in tech.get_by_role("status").first.inner_text()
    tech.goto(mail_url)
    assert tech.locator('[aria-current="step"]').inner_text() == "Répondu"
    tech.get_by_role("button", name="Clôturer").click()
    tech.get_by_text("Action enregistrée.").wait_for()
    assert tech.locator('[aria-current="step"]').inner_text() == "Clôturé"
    history = tech.locator("#history").locator("xpath=..").inner_text()
    for step in ("Enregistrement", "Imputation", "Prise en charge", "Réponse", "Clôture"):
        assert step in history
    shot(tech, "2-closed-history")
    assert number

    for page in (agent, sg, tech):
        assert page.errors == []  # type: ignore[attr-defined]


def test_unit_scope_and_confidentiality(browser):
    """A11/A12: the head of unit only sees their unit; confidential subjects are masked for the agent."""
    tech = session(browser, "technique")
    tech.goto(f"{BASE}/mail?view=all")
    rows = tech.locator("tbody tr").all_inner_texts()
    assert rows and all("Service technique" in r for r in rows)

    sg = session(browser, "sg")
    sg.goto(f"{BASE}/mail?view=all&q=Mise+en+demeure")
    row = sg.locator("tbody tr", has_text="Mise en demeure").first.inner_text()
    number = re.search(r"IN-\d{4}-\d{5}", row).group(0)             # independent of how many mails exist
    agent = session(browser, "agent")
    agent.goto(f"{BASE}/mail?view=all&q={number}")
    page_text = agent.locator("tbody").inner_text()
    assert number in page_text and "Courrier confidentiel" in page_text and "Mise en demeure" not in page_text


def test_mayor_sees_everything_but_has_no_action(browser):
    maire = session(browser, "maire")
    maire.goto(f"{BASE}/mail?view=all")
    maire.locator("tbody tr a").first.click()
    maire.get_by_text("Aucune action possible pour vous sur ce courrier.").wait_for()
    assert maire.get_by_role("link", name="Répondre").count() == 0


def test_dismiss_requires_reason_and_english_interface(browser):
    """A09 with the interface switched to English; the reason is mandatory."""
    sg = session(browser, "sg")
    sg.get_by_role("link", name="Enregistrer un courrier").first.click()
    sg.get_by_label("Correspondant").select_option(label="Paul Etoundi")
    sg.get_by_label("Objet").fill("Prospectus")
    sg.get_by_role("button", name="Enregistrer").click()
    sg.wait_for_url(re.compile(r"\?registered=1"))

    sg.locator("summary[aria-label='Compte']").click()
    sg.get_by_role("button", name="English").click()
    sg.get_by_role("heading", name="Processing").wait_for()
    sg.get_by_text("File without action").click()
    sg.get_by_role("button", name="Confirm").click()
    assert "Please correct" in sg.locator("aside [role=alert]").inner_text()
    sg.get_by_label("Reason").fill("Advertising")
    sg.get_by_role("button", name="Confirm").click()
    sg.get_by_text("Action saved.").wait_for()
    assert sg.locator('[aria-current="step"]').inner_text() == "Filed without action"
    sg.locator("summary[aria-label='Account']").click()
    sg.get_by_role("button", name="Français").click()
    sg.get_by_role("heading", name="Traitement").wait_for()


def test_phone_layout(browser):
    page = session(browser, "sg", viewport={"width": 390, "height": 844}, color_scheme="dark")
    assert page.get_by_role("navigation", name="Navigation principale").last.is_visible()
    assert page.locator("main ul.card li").count() > 0  # card list instead of the table
    shot(page, "3-phone-dark")


def test_configuration_screen_parameters_checks_numbering(browser):
    """Configuration screen (skill §9): P03 edited and reset, P01 locked, checks C01–C02, next numbers."""
    from playwright.sync_api import expect
    sg = session(browser, "sg", accept_downloads=True)
    sg.set_default_timeout(60_000)
    sg.goto(f"{BASE}/settings")
    sg.locator("main a[href=\"/settings/correspondence\"]").click()
    sg.wait_for_url(re.compile(r"/settings/correspondence$"))
    sg.wait_for_load_state("networkidle")
    assert sg.get_by_text("Module configuré.").is_visible()
    assert sg.get_by_text(re.compile(r"Prochain numéro : IN-\d{4}-\d{5}")).count() or \
        sg.locator("dd", has_text=re.compile(r"IN-\d{4}-\d{5}")).count()
    days = sg.locator("form", has=sg.get_by_label(re.compile("P03")))
    days.get_by_label(re.compile("P03")).fill("400")
    days.get_by_role("button", name="Enregistrer").click()
    expect(days.get_by_role("alert")).to_contain_text("maximum")
    days.get_by_label(re.compile("P03")).fill("10")
    days.get_by_role("button", name="Enregistrer").click()
    expect(days.get_by_text("Réglé pour l'entité")).to_be_visible()
    days.get_by_role("button", name="Revenir à la valeur héritée").click()
    expect(days.get_by_text("Valeur par défaut")).to_be_visible()
    incoming = sg.locator("form", has=sg.get_by_label(re.compile("P01")))
    assert incoming.get_by_text("Verrouillé : déjà utilisé").is_visible()   # mail registered this year
    with sg.expect_download() as dl:
        sg.get_by_role("link", name="Exporter (YAML)").click()
    assert dl.value.suggested_filename.startswith("omni-config-")
    assert not sg.errors  # type: ignore[attr-defined]
    agent = session(browser, "agent")
    agent.goto(f"{BASE}/settings/correspondence")
    assert agent.get_by_role("button", name="Enregistrer").count() == 0     # read-only without the right
