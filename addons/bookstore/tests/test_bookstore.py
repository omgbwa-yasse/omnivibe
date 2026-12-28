"""Add-on bookstore: ISBN check and normalisation, catalogue lookup, school list sold as kits."""

from decimal import Decimal

import pytest

from addons.bookstore import services as s
from addons.bookstore.models import Book, SchoolLevel, SchoolList, SchoolListItem
from addons.bookstore.workflows import list_flow
from addons.sales_retail.models import Packaging
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, product, stock_in, world


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("bookstore", extra=("sales.operate", "sales.view"))
    from addons.bookstore import defaults

    defaults.install(w.a)
    w.maths = product(w.a, "Maths 6e", price="4500", cost="3000")
    w.book = Book(entity=w.a, product=w.maths, isbn="2-01-020619-3")
    s.validate_book(w.book)
    w.book.save()
    w.notebook = product(w.a, "Cahier 100 pages", price="300", cost="180")
    w.pack = Packaging.objects.create(
        entity=w.a, product=w.notebook, name="Paquet de 10", units=Decimal("10"), sale_price=Decimal("2800")
    )
    w.ruler = product(w.a, "Règle 30 cm", price="250", cost="100")
    for p, q in ((w.maths, 20), (w.notebook, 100), (w.ruler, 1)):
        stock_in(w.a, p, q)
    w.list = SchoolList.objects.create(
        entity=w.a,
        school=contact(w.a, "Lycée Joss", kind="organization"),
        level=SchoolLevel.objects.get(entity=w.a, code="6e"),
        school_year="2026-2027",
    )
    SchoolListItem.objects.create(entity=w.a, list=w.list, product=w.maths)
    SchoolListItem.objects.create(entity=w.a, list=w.list, product=w.notebook, packaging=w.pack)
    SchoolListItem.objects.create(entity=w.a, list=w.list, product=w.ruler, optional=True)
    return w


def test_contract_defaults(w):
    assert_contract("bookstore")
    assert_defaults_idempotent("bookstore", w.a)


def test_rg01_isbn(w):
    assert w.book.isbn == "9782010206191"  # ISBN-10 converted to ISBN-13
    assert s.normalize_isbn("978-2-01-020619-1") == "9782010206191"
    for bad in ("2-01-020619-8", "9782010206190", "12345"):
        with pytest.raises(Exception, match="RG01"):
            s.normalize_isbn(bad)
    assert s.by_isbn(w.a.pk, "2010206193").product_id == w.maths.pk


def test_rg02_rg03_sell_list(w):
    with pytest.raises(Exception, match="RG02"):
        s.sell_list(w.list, w.manager, {})
    sl = list_flow.run(w.list, "publish", actor=w.manager)
    assert s.list_total(sl)["required"] == "7300.00"
    with pytest.raises(Exception, match="RG03"):
        s.sell_list(sl, w.manager, {"kits": 2, "with_optional": True})  # 1 ruler for 2 kits
    out = s.sell_list(sl, w.manager, {"kits": 2})
    assert out["total"] == "14600.00"
    from modules.sales.models import SalesLine

    assert (
        sum(ln.quantity for ln in SalesLine.objects.filter(document_id=out["invoice_id"])) == 22
    )  # 2 books, 20 notebooks
