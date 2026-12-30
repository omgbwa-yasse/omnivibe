"""Add-on public_tenders_office: rights of the response (RG01), pieces (RG02, RG03) and price schedule (RG04)."""
import io
import zipfile

import pytest

from addons.office_sheets import book
from addons.public_tenders_office import services as po
from modules.office import services as office
from modules.office.models import Document as Page
from modules.public_tenders import services as s
from modules.public_tenders import workflows as w
from modules.public_tenders.models import Bid
from modules.public_tenders.tests.test_public_tenders import go, line, make_bid
from omni.core.models import RecordAttachment
from omni.core.permissions import PermissionDenied
from omni.testing import PositionFactory, holder
from omni.vertical import BusinessRuleError
from omni.vertical_testing import module_perms, world

pytestmark = pytest.mark.django_db
MODULES = ("public_tenders", "office", "office_word", "office_sheets", "public_tenders_office")


@pytest.fixture
def x():
    from modules.public_tenders.models import Buyer
    x = world(*MODULES)
    x.boss = holder(PositionFactory(unit=x.unit), *module_perms("public_tenders"), *module_perms("office"))
    x.reader = holder(PositionFactory(unit=x.unit), "public_tenders.view_piece", "office.view_document")
    x.buyer = Buyer.objects.create(entity=x.a, name="Commune")
    return x


def page(result):
    return Page.objects.get(pk=int(result["open"].rsplit("/", 1)[1]))


def test_rg01_rg03_a_piece_written_together_goes_into_the_file(x):
    b = go(make_bid(x), x)
    p = b.pieces.get(type__code="method")
    d = page(po.write_online(p, x.manager))
    assert page(po.write_online(p, x.boss)) == d                             # one live copy
    assert [po.level(d, u) for u in (x.manager, x.boss, x.reader, x.nobody)] == ["edit", "edit", "view", ""]
    with pytest.raises(BusinessRuleError):                                   # a title alone is not a piece
        w.piece_flow.run(p, "ready", actor=x.manager)
    from modules.office.kinds import KINDS
    d.content = KINDS["word"].from_markdown("# Méthodologie\n\nTrois équipes sur le terrain.")
    d.text = KINDS["word"].to_text(d.content)
    d.save()
    w.piece_flow.run(p, "ready", actor=x.manager)
    assert po.level(d, x.manager) == "view"
    r = s.build_package(b, x.manager)
    names = zipfile.ZipFile(io.BytesIO(s.read_file(RecordAttachment.objects.get(name=r["file"])))).namelist()
    assert any(n.startswith("2_") and n.endswith(".docx") for n in names)


def test_rg02_an_attached_word_file_is_the_starting_point(x):
    from modules.office.kinds import KINDS
    b = go(make_bid(x), x)
    p = b.pieces.first()
    data = KINDS["word"].exporter("docx").dump(KINDS["word"].from_markdown("Modèle de l'acheteur"), None, "T")
    s.attach(p, x.manager, "modele.docx", data, "application/octet-stream")
    d = page(po.write_online(p, x.manager))
    assert "Modèle de l'acheteur" in d.text and d.kind == "word"
    with pytest.raises(PermissionDenied):
        po.write_online(b.pieces.last(), x.reader)


def test_rg04_price_schedule_and_back(x):
    b = go(make_bid(x), x)
    line(b, x, cost=100, price=150, qty=10, code="101")
    d = page(po.open_prices(b, x.manager))
    cells = d.content["sheets"][0]["cells"]
    assert (cells["A2"]["v"], cells["D2"]["v"], cells["F2"]["v"]) == ("101", 10, 150)
    cells["F2"]["v"] = 200.5
    cells |= {k: book.typed(v) for k, v in {"A3": "102", "B3": "Câble", "C3": "m", "D3": "20,5", "F3": "10"}.items()}
    d.save()
    office.publish(d, x.manager)
    assert Bid.objects.get(pk=b.pk).total == 2210 and b.prices.count() == 2
    office.publish(d, x.manager)
    assert b.prices.count() == 2
    assert po.origin(d)["href"] == f"/apps/public_tenders/bids/{b.pk}"
