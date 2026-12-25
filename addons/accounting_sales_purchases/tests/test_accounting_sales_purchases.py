"""Add-on accounting_sales_purchases: RG01–RG06."""
from decimal import Decimal

import pytest

from addons.accounting_sales_purchases import services as link
from addons.accounting_sales_purchases.models import Posting
from modules.accounting import services as acc
from modules.accounting.models import JournalEntry
from modules.purchases import services as purchases
from modules.sales import services as sales
from omni.core import settings as st
from omni.sector_testing import shop_world
from omni.testing import UserFactory

pytestmark = pytest.mark.django_db


@pytest.fixture
def w():
    w = shop_world()
    acc.install_defaults(entity_id=w.entity.id)
    return w


def lines(entry):
    out = {}
    for ln in entry.lines.select_related("account"):
        d, c = out.get(ln.account.code, (Decimal(0), Decimal(0)))
        out[ln.account.code] = (d + ln.debit, c + ln.credit)
    return out


def test_rg01_invoice_entry_goods_services_vat(w, django_capture_on_commit_callbacks):
    p, svc = w.product("Ciment"), w.product("Pose", kind="service")
    with django_capture_on_commit_callbacks(execute=True):
        inv = sales.create_document(entity=w.entity, customer=w.contact("Batimat"), post=True, lines=[
            {"product": p, "label": "Ciment", "quantity": 2, "unit_price": 1000, "tax_rate": "19.25"},
            {"product": svc, "label": "Pose", "quantity": 1, "unit_price": 2000, "tax_rate": "19.25"}])
    e = JournalEntry.objects.get(source="sales", source_ref=str(inv.pk))
    assert e.state == "posted" and e.journal.kind == "sale"
    assert lines(e) == {"411": (inv.total, 0), "701": (0, Decimal("2000.00")), "706": (0, Decimal("2000.00")),
                        "4431": (0, inv.tax)}
    assert link.post_sales(inv).entry == e and JournalEntry.objects.filter(source="sales").count() == 1   # RG06


def test_rg02_rg03_credit_note_split_and_cancel_reversed(w, django_capture_on_commit_callbacks):
    p = w.product("Tôle")
    with django_capture_on_commit_callbacks(execute=True):
        inv = sales.create_document(entity=w.entity, customer=w.contact(), post=True, lines=[
            {"product": p, "label": "Tôle", "quantity": 1, "unit_price": 10000, "tax_rate": "19.25"}])
    with django_capture_on_commit_callbacks(execute=True):
        cn = sales.credit_note(inv, amount="2385", reason="remise")
    e = JournalEntry.objects.get(source="sales", source_ref=str(cn.pk))
    assert lines(e) == {"701": (Decimal("2000.00"), 0), "4431": (Decimal("385.00"), 0), "411": (0, Decimal("2385.00"))}
    with django_capture_on_commit_callbacks(execute=True):
        sales.cancel(cn)
    assert JournalEntry.objects.filter(reversal_of=e).exists()
    assert Posting.objects.get(ref=f"{cn.pk}:cancel").state == "done"


def test_rg04_partial_receptions_posted_by_delta(w, django_capture_on_commit_callbacks):
    p, svc = w.product("Riz"), w.product("Transport", kind="service")
    supplier = w.contact("Grossiste", "company")
    po = purchases.create_order(entity=w.entity, supplier=supplier, confirm=True, lines=[
        {"product": p, "quantity": 10, "unit_price": 500}, {"product": svc, "quantity": 1, "unit_price": 2000}])
    rice = po.lines.get(product=p)
    with django_capture_on_commit_callbacks(execute=True):
        purchases.receive(po, quantities={str(rice.pk): 4})
    with django_capture_on_commit_callbacks(execute=True):
        purchases.receive(po)
    first, second = sorted(JournalEntry.objects.filter(source="purchases"),          # UUID pks: sort by total
                           key=lambda e: Decimal(e.source_ref.split(":")[1]))
    assert first.journal.kind == "purchase"
    assert lines(first) == {"601": (Decimal("2000.00"), 0), "401": (0, Decimal("2000.00"))}
    assert lines(second) == {"601": (Decimal("3000.00"), 0), "605": (Decimal("2000.00"), 0),
                             "401": (0, Decimal("5000.00"))}
    assert link.post_reception(po) is None                                    # nothing new


def test_rg05_rg06_missing_account_failed_then_retried(w, django_capture_on_commit_callbacks):
    root = UserFactory(is_superuser=True)
    st.set_setting(link.NAME, "revenue_goods", "709999", actor=root, target_id=w.entity.pk)   # unknown account
    p = w.product("Sac")
    with django_capture_on_commit_callbacks(execute=True):
        inv = sales.create_document(entity=w.entity, customer=w.contact(), post=True,
                                    lines=[{"product": p, "label": "Sac", "unit_price": 100}])
    inv.refresh_from_db()
    row = Posting.objects.get(ref=str(inv.pk))
    assert inv.state == "posted" and row.state == "failed" and row.error
    st.set_setting(link.NAME, "revenue_goods", "", actor=root, target_id=w.entity.pk)
    assert link.retry_failed() == 1 and Posting.objects.get(ref=str(inv.pk)).state == "done"


def test_rg01_walk_in_sale_uses_generic_partner(w, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        inv = sales.create_document(entity=w.entity, customer=None, post=True, lines=[
            {"label": "Vente comptoir", "quantity": 1, "unit_price": 5000, "tax_rate": "0"}])
    assert Posting.objects.get(ref=str(inv.pk)).state == "done"
    ln = JournalEntry.objects.get(source="sales", source_ref=str(inv.pk)).lines.get(account__code="411")
    assert ln.partner_name == "Client divers"
