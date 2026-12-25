"""Browser journeys of the finance group (25 accounting, 26 tax engine, 27 treasury).

Same requirements as test_core_pages.py: live servers, OMNI_E2E=1. The demo entity uses the Cameroon pack
(SYSCOHADA, XAF); the journeys install its defaults from the screens when they are missing.
"""
from __future__ import annotations

import re
import uuid

from playwright.sync_api import expect

from tests.e2e.conftest import SKIP, _visit

pytestmark = SKIP


def _choose(select, pattern: str) -> None:
    """Select the first option whose text matches `pattern`."""
    option = select.locator("option").filter(has_text=re.compile(pattern)).first
    select.select_option(option.get_attribute("value"))


def _install_if_needed(page, label: str) -> None:
    button = page.get_by_role("button", name=label)
    if button.count():
        button.first.click()
        page.wait_for_load_state("networkidle")
        page.reload()
        page.wait_for_load_state("networkidle")


def test_accounting_installs_and_posts_an_entry(page):
    _visit(page, "/accounting")
    _install_if_needed(page, "Installer le plan et les journaux du pack pays")
    _visit(page, "/accounting?tab=new")
    form = page.locator("form", has=page.locator("input[name=account_0]"))
    _choose(form.locator("select[name=journal]"), r"^VT")
    form.locator("input[name=date]").fill("2026-12-15")
    label = f"Facture E2E {uuid.uuid4().hex[:6]}"
    form.locator("input[name=label]").fill(label)
    for i, (acc, partner, debit, credit) in enumerate((("411", "Client E2E", "119250", ""), ("701", "", "", "100000"),
                                                      ("4431", "", "", "19250"))):
        form.locator(f"input[name=account_{i}]").fill(acc)
        form.locator(f"input[name=partner_{i}]").fill(partner)
        form.locator(f"input[name=debit_{i}]").fill(debit)
        form.locator(f"input[name=credit_{i}]").fill(credit)
    form.locator("input[name=post]").check()
    form.locator("button[type=submit]").click()
    page.wait_for_url(re.compile(r"/accounting/entries/[0-9a-f-]{36}$"))
    page.wait_for_load_state("networkidle")
    expect(page.get_by_text(label).first).to_be_visible()
    expect(page.get_by_text("Validée").first).to_be_visible()
    expect(page.get_by_text(re.compile(r"VT-2026-\d{5}")).first).to_be_visible()


def test_accounting_unbalanced_entry_is_refused(page):
    _visit(page, "/accounting?tab=new")
    form = page.locator("form", has=page.locator("input[name=account_0]"))
    form.locator("input[name=date]").fill("2026-12-15")
    form.locator("input[name=label]").fill("Déséquilibrée")
    form.locator("input[name=account_0]").fill("411")
    form.locator("input[name=partner_0]").fill("Client")
    form.locator("input[name=debit_0]").fill("100")
    form.locator("input[name=account_1]").fill("701")
    form.locator("input[name=credit_1]").fill("90")
    form.locator("button[type=submit]").click()
    expect(page.get_by_text(re.compile("n'est pas équilibrée")).first).to_be_visible()
    assert "/accounting/entries/" not in page.url


def test_accounting_reports_and_ledger(page):
    for tab, heading in (("balance", None), ("statements", "Bilan"), ("taxes", "TVA collectée"),
                         ("settings", "Clôturer l'exercice")):
        _visit(page, f"/accounting?tab={tab}&start=2026-01-01&end=2026-12-31")
        if heading:
            expect(page.get_by_text(heading).first).to_be_visible()
    _visit(page, "/accounting?tab=balance&start=2026-01-01&end=2026-12-31")
    expect(page.get_by_role("row", name=re.compile(r"^411 Clients ")).first).to_be_visible()
    page.get_by_role("link", name="411", exact=True).first.click()
    page.wait_for_url(re.compile(r"/accounting/accounts\?account=411$"))
    page.wait_for_load_state("networkidle")
    expect(page.get_by_text("Grand livre").first).to_be_visible()
    expect(page.get_by_text("Client E2E").first).to_be_visible()


def test_taxes_simulator_cameroon_vat(page):
    _visit(page, "/taxes")
    _install_if_needed(page, "Installer les taxes du pack pays")
    _visit(page, "/taxes?amount=100000&group=tva_19_25&direction=sale")
    simulator = page.get_by_role("region", name="Simulateur de calcul")
    expect(simulator.get_by_text(re.compile(r"119\s?250")).first).to_be_visible()
    expect(simulator.get_by_text(re.compile(r"17\s?500")).first).to_be_visible()


def test_treasury_account_movement_and_detail(page):
    _visit(page, "/treasury")
    code = f"e2e{uuid.uuid4().hex[:5]}"
    form = page.locator("form", has=page.locator("input[name=opening_balance]"))
    form.locator("input[name=code]").fill(code)
    form.locator("input[name=name]").fill(f"Caisse {code}")
    form.locator("select[name=kind]").select_option("cash")
    form.locator("input[name=opening_balance]").fill("50000")
    form.locator("input[name=opening_date]").fill("2026-01-01")
    form.locator("button[type=submit]").click()
    page.wait_for_load_state("networkidle")
    page.reload()
    expect(page.get_by_text(f"Caisse {code}").first).to_be_visible()

    move = page.locator("form", has=page.locator("input[name=counterparty]"))
    _choose(move.locator("select[name=account_id]"), f"Caisse {code}")
    move.locator("select[name=direction]").select_option("out")
    move.locator("input[name=amount]").fill("80000")
    move.locator("input[name=date]").fill("2026-12-15")
    move.locator("input[name=label]").fill("Achat refusé")
    move.locator("button[type=submit]").click()
    expect(page.get_by_text(re.compile("Fonds insuffisants")).first).to_be_visible()      # RG02

    move.locator("input[name=amount]").fill("2000")
    move.locator("input[name=label]").fill("Fournitures E2E")
    move.locator("button[type=submit]").click()
    page.wait_for_load_state("networkidle")

    page.get_by_role("link", name=re.compile(f"Caisse {code}")).first.click()
    page.wait_for_url(re.compile(r"/treasury/[0-9a-f-]{36}$"))
    page.wait_for_load_state("networkidle")
    expect(page.get_by_text("Fournitures E2E").first).to_be_visible()
    expect(page.get_by_text("Arrêté de caisse").first).to_be_visible()
