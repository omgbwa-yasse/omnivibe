"""Add-on analytic_projects: RG01–RG04."""

from decimal import Decimal

import pytest
from django.utils import timezone

from addons.analytic_projects import services as s
from modules.accounting import services as acc
from modules.accounting.models import FiscalYear, Ledger
from modules.analytic.models import AnalyticLine, Section
from modules.projects.tests.conftest import office  # noqa: F401 — fixture reused
from modules.sales import services as sales

pytestmark = pytest.mark.django_db


@pytest.fixture
def w(office, django_capture_on_commit_callbacks):  # noqa: F811
    with django_capture_on_commit_callbacks(execute=True):
        office.p = office.make(budget_amount=Decimal("1000000"))
    acc.install_defaults(entity_id=office.hall.pk)
    ledger = Ledger.objects.get(entity=office.hall)
    if not FiscalYear.objects.filter(ledger=ledger).exists():
        acc.open_fiscal_year(actor=None, ledger=ledger, start=timezone.localdate().replace(month=1, day=1))
    office.cap = django_capture_on_commit_callbacks
    return office


def test_rg01_section_created_with_project(w):
    sec = Section.objects.get(axis__code="projects")
    assert sec.name == w.p.name and sec.is_active


def test_rg03_rg04_invoice_lines_go_to_project(w):
    from modules.contacts.models import Contact

    c = Contact.objects.create(entity=w.hall, name="Ministère", kind="company")
    doc = sales.create_document(
        entity=w.hall,
        customer=c,
        origin=f"projects:{w.p.pk}:time",
        lines=[{"label": "Temps passés", "unit_price": Decimal("300000")}],
    )
    with w.cap(execute=True):
        acc.post_entry(
            actor=None,
            entity_id=w.hall.pk,
            journal_code="OD",
            date=timezone.localdate(),
            label="Facture",
            source="sales",
            source_ref=str(doc.pk),
            lines=[
                acc.LineIn("411", debit=Decimal("300000"), partner_ref=str(c.pk), partner_name=c.name),
                acc.LineIn("706", credit=Decimal("300000")),
            ],
        )
    lines = AnalyticLine.objects.filter(axis__code="projects")
    assert lines.count() == 1 and lines.get().amount == Decimal("-300000")
    row = s.board(w.hall.pk)[0]
    assert row["income"] == "300000" and row["margin"] == "300000" and row["consumed"] == 0
    entry_id = str(lines.get().entry_id)
    assert s.allocate(w.hall.pk, entry_id) == 0  # once
