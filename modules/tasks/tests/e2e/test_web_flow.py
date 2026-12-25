"""Web journeys of module 12 and of the add-on correspondence_tasks (Playwright).

Live servers seeded with seed_correspondence_demo then seed_tasks_demo:

    OMNI_E2E_URL=http://127.0.0.1:3000 pytest modules/tasks/tests/e2e

Skipped when OMNI_E2E_URL is not set. Re-runnable: created records carry a random suffix.
"""
from __future__ import annotations

import os
import re
import uuid

import pytest

BASE = os.environ.get("OMNI_E2E_URL")
PASSWORD = os.environ.get("OMNI_E2E_PASSWORD", "omni-demo")
UUID_URL = re.compile(r"/[0-9a-f-]{36}$")
pytestmark = pytest.mark.skipif(not BASE, reason="OMNI_E2E_URL not set (live servers required)")


@pytest.fixture(scope="module")
def browser():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


def session(browser, username: str, start: str = "/tasks"):
    page = browser.new_context(viewport={"width": 1366, "height": 900}).new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"{BASE}{start}")
    page.get_by_label("Identifiant").fill(username)
    page.get_by_label("Mot de passe").fill(PASSWORD)
    page.get_by_role("button", name="Se connecter").click()
    page.wait_for_url(re.compile(re.escape(start) + r"$"))
    page.errors = errors  # type: ignore[attr-defined]
    return page


def done(page) -> None:
    page.get_by_text("Action enregistrée.").wait_for()


def step(page, label: str) -> None:
    """Wait until the status bar shows `label` (the confirmation text may still be the previous one)."""
    from playwright.sync_api import expect
    expect(page.locator('[aria-current="step"]')).to_have_text(label)


def test_a01_a02_a05_a06_task_with_subtask(browser):
    title = f"Préparer le budget {uuid.uuid4().hex[:5]}"
    sg = session(browser, "sg")
    sg.get_by_role("link", name="Nouvelle tâche").click()
    sg.get_by_label("Intitulé").fill(title)
    sg.get_by_label("Personne").select_option(label="Awa Nkolo")
    sg.get_by_label("Priorité").select_option("high")
    sg.get_by_role("button", name="Enregistrer").click()
    sg.wait_for_url(UUID_URL)
    task_url = sg.url
    sg.get_by_role("link", name="Ajouter une sous-tâche").click()
    sg.get_by_label("Intitulé").fill("Rassembler les chiffres")
    sg.get_by_label("Personne").select_option(label="Awa Nkolo")
    sg.get_by_role("button", name="Enregistrer").click()
    sg.wait_for_url(task_url)
    assert sg.get_by_role("link", name="Rassembler les chiffres").is_visible()

    agent = session(browser, "agent")
    assert agent.get_by_role("link", name=title).is_visible()            # “Mes tâches”
    agent.get_by_role("link", name=title).click()
    agent.wait_for_url(UUID_URL)
    agent.wait_for_load_state("networkidle")
    agent.get_by_role("button", name="Terminer").click()
    assert "sous-tâches" in agent.locator("aside [role=alert]").inner_text()  # subtask still open
    agent.get_by_role("link", name="Rassembler les chiffres").click()
    # The parent URL already ends with a UUID: wait for the subtask's own heading instead.
    agent.get_by_role("heading", name="Rassembler les chiffres").wait_for()
    agent.wait_for_load_state("networkidle")
    agent.get_by_role("button", name="Terminer").click()
    done(agent)
    agent.goto(task_url)
    agent.wait_for_load_state("networkidle")  # let React hydrate the form before clicking
    agent.get_by_role("button", name="Prendre en charge").click()
    step(agent, "En cours")
    agent.get_by_role("button", name="Terminer").click()
    step(agent, "Terminée")
    history = agent.locator("#history").locator("xpath=..").inner_text()
    assert all(s in history for s in ("Création", "Prise en charge", "Fin"))
    assert agent.errors == [] and sg.errors == []  # type: ignore[attr-defined]


def test_addon_mail_assignment_creates_a_unit_task(browser):
    """116 → 12: assigning a mail creates a task in the unit's board; the head takes it."""
    subject = f"Demande d'intervention {uuid.uuid4().hex[:5]}"
    sg = session(browser, "sg", "/mail")
    sg.get_by_role("link", name="Enregistrer un courrier").first.click()
    sg.get_by_label("Correspondant").select_option(label="ENEO Cameroun")
    sg.get_by_label("Objet").fill(subject)
    sg.get_by_label("Imputer à").select_option(label="Service technique")
    sg.get_by_role("button", name="Enregistrer").click()
    sg.wait_for_url(re.compile(r"\?registered=1"))
    number = re.search(r"(IN-\d{4}-\d{5})", sg.get_by_role("status").first.inner_text()).group(1)
    sg.reload()
    assert sg.get_by_text("Tâche de traitement").is_visible()          # link shown on the mail

    tech = session(browser, "technique")
    tech.goto(f"{BASE}/tasks?scope=unit&view=board")
    card = tech.locator("li.card", has_text=f"Traiter le courrier {number}")
    card.wait_for()
    card.get_by_role("button", name="Prendre en charge").click()
    tech.locator("section", has_text="En cours").locator("li.card", has_text=number).wait_for()
    tech.goto(f"{BASE}/tasks?scope=mine")
    assert tech.get_by_role("link", name=f"Traiter le courrier {number}").is_visible()  # now assigned to him
    assert tech.errors == []  # type: ignore[attr-defined]


def test_a07_cancel_needs_reason_and_mayor_has_no_action(browser):
    sg = session(browser, "sg")
    sg.get_by_role("link", name="Nouvelle tâche").click()
    sg.get_by_label("Intitulé").fill(f"Tâche à annuler {uuid.uuid4().hex[:5]}")
    sg.get_by_role("button", name="Enregistrer").click()
    sg.wait_for_url(UUID_URL)
    task_url = sg.url
    sg.get_by_text("Annuler la tâche").click()
    sg.get_by_role("button", name="Confirmer l'annulation").click()
    assert "Corrigez" in sg.locator("aside [role=alert]").inner_text()
    sg.get_by_label("Motif").fill("Doublon")
    sg.get_by_role("button", name="Confirmer l'annulation").click()
    done(sg)
    assert sg.locator('[aria-current="step"]').inner_text() == "Annulée"
    assert sg.get_by_role("button", name="Rouvrir").is_visible()

    maire = session(browser, "maire")
    maire.goto(task_url)
    assert maire.get_by_text("Aucune action possible pour vous sur cette tâche.").is_visible()
