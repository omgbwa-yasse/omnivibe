"""Module 148: a test per business rule (docs/02-fonctionnalites.md), then a whole journey."""
import datetime as dt
import io
import zipfile
from decimal import Decimal as D

import pytest
from django.utils import timezone

from modules.public_tenders import services as s
from modules.public_tenders import workflows as w
from modules.public_tenders.models import (
    Acceptance,
    Amendment,
    Appeal,
    Bid,
    Buyer,
    Contract,
    Criterion,
    Guarantee,
    LossReason,
    Notice,
    Piece,
    PriceLine,
    PublicHoliday,
    RuleSet,
    ServiceOrder,
    Statement,
    VaultDocument,
    Watch,
)
from omni.core.models import RecordAttachment
from omni.core.settings import set_setting
from omni.testing import PositionFactory, holder
from omni.vertical import BusinessRuleError
from omni.vertical_testing import (
    assert_contract,
    assert_defaults_idempotent,
    assert_isolated,
    client,
    module_perms,
    world,
)

pytestmark = pytest.mark.django_db
M = "public_tenders"


@pytest.fixture
def x():
    x = world(M, "notifications")
    x.boss = holder(PositionFactory(unit=x.unit), *module_perms(M))
    x.buyer = Buyer.objects.create(entity=x.a, name="Commune de Yaoundé II", region="Centre")
    x.rules = RuleSet.objects.get(entity=x.a, code="CM")
    return x


def notice(x, days=30, ref="001/AONO/2027", **kw):
    kw.setdefault("title", "Fourniture de matériel informatique")
    n = Notice(entity=x.a, buyer=x.buyer, reference=ref, deadline=timezone.now() + dt.timedelta(days=days),
               created_by=x.manager, updated_by=x.manager, **kw)
    s.notice_rules(n, True)
    n.save()
    return n


def make_bid(x, **kw):
    b = Bid(entity=x.a, notice=kw.pop("notice", None) or notice(x), manager=x.manager, created_by=x.manager,
            updated_by=x.manager, **kw)
    s.bid_rules(b, True)
    b.save()
    return b


def attach(obj, x, name="piece.pdf", data=b"%PDF-1.4"):
    return s.attach(obj, x.manager, name, data, "application/pdf")


def line(b, x, cost=100, price=150, qty=10, code="1"):
    p = PriceLine(entity=x.a, bid=b, code=code, label="Ordinateur", quantity=D(qty), unit_cost=D(cost),
                  unit_price=D(price), created_by=x.manager)
    s.price_rules(p, True)
    p.save()
    return p


def go(b, x, score=4):
    for a in b.assessments.all():
        a.score = score
        a.save()
    b = w.bid_flow.run(b, "ask", actor=x.manager)
    return w.bid_flow.run(b, "go", actor=x.boss, data={"reason": "Marché stratégique"} if score < 3 else {})


def complete(b, x):
    line(b, x)
    for p in b.pieces.all():
        attach(p, x)
        p = w.piece_flow.run(p, "ready", actor=x.manager)
        w.piece_flow.run(p, "approve", actor=x.boss)
    b.refresh_from_db()
    return b


def submitted(x, **kw):
    b = complete(go(make_bid(x, **kw), x), x)
    b = w.bid_flow.run(b, "ready", actor=x.manager)
    attach(b, x, "recepisse.pdf")
    return w.bid_flow.run(b, "submit", actor=x.manager, data={"receipt": "R-77"})


def refused(code, fn, *a, **kw):
    with pytest.raises(BusinessRuleError) as e:
        fn(*a, **kw)
    assert e.value.rule == code, e.value
    return e.value


def test_contract_and_defaults(x):
    assert_contract(M)
    assert_defaults_idempotent(M, x.a)
    assert not RuleSet.objects.filter(entity=x.a, checked=True).exists()     # « to be checked » on delivery


def test_isolation(x):
    n = notice(x)
    assert_isolated(x.api_b, f"{M}/notices", n.pk)


def test_rg01_dates_of_a_notice(x):
    refused("RG01", notice, x, published_on=timezone.localdate() + dt.timedelta(days=60))
    refused("RG01", notice, x, opening_at=timezone.now())


def test_rg01_a_moved_deadline_moves_the_pieces_and_tells_people(x):
    from modules.notifications.models import Notification
    b = go(make_bid(x), x)
    p = b.pieces.first()
    n = Notice.objects.get(pk=b.notice_id)
    n.deadline += dt.timedelta(days=7)
    s.notice_rules(n, False)
    n.save()
    assert Piece.objects.get(pk=p.pk).due_on == p.due_on + dt.timedelta(days=7)
    assert Notification.objects.filter(recipient=x.manager, event="deadline.moved").exists()


def test_rg02_alerts_match_words_without_accents(x):
    from modules.notifications.models import Notification
    a = Watch(entity=x.a, name="Info", user=x.boss, keywords="matériel informatique, serveur", excluded="mobilier",
              created_by=x.manager)
    s.watch_rules(a, True)
    a.save()
    notice(x)
    assert Notification.objects.filter(recipient=x.boss, event="notice.matched").count() == 1
    assert not s.matches(a, notice(x, ref="2", title="Matériel informatique et mobilier"))
    assert not s.matches(a, notice(x, ref="3", title="Observeurs"))          # a word starts where it starts
    refused("RG02", s.watch_rules, Watch(entity=x.a, name="Vide", created_by=x.manager), True)


def test_rg03_one_open_response_before_the_deadline(x):
    b = make_bid(x)
    assert b.notice.status == "new" and Notice.objects.get(pk=b.notice_id).status == "answered"
    refused("RG03", make_bid, x, notice=b.notice)
    late = notice(x, ref="4")
    Notice.objects.filter(pk=late.pk).update(deadline=timezone.now() - dt.timedelta(hours=1))
    refused("RG03", make_bid, x, notice=Notice.objects.get(pk=late.pk))
    assert b.assessments.count() == Criterion.objects.filter(entity=x.a).count()


def test_rg04_grid_decision_and_two_people(x):
    b = make_bid(x)
    refused("RG04", w.bid_flow.run, b, "ask", actor=x.manager)
    for a in b.assessments.all():
        a.score = 1
        a.save()
    b.refresh_from_db()
    assert b.score == 20
    b = w.bid_flow.run(b, "ask", actor=x.manager)
    refused("RG04", w.bid_flow.run, b, "go", actor=x.manager, data={"reason": "ok"})
    refused("RG04", w.bid_flow.run, b, "go", actor=x.boss)
    b = w.bid_flow.run(b, "go", actor=x.boss, data={"reason": "Client historique"})
    assert (b.status, b.decided_by, b.status_reason) == ("preparing", x.boss, "Client historique")


def test_rg04_no_go_sets_the_notice_aside(x):
    b = w.bid_flow.run(make_bid(x), "no_go", actor=x.boss, data={"reason": "Trop loin"})
    assert b.status == "declined" and Notice.objects.get(pk=b.notice_id).status == "ignored"


def test_rg05_file_filled_from_the_list_and_the_vault(x):
    t = s.PieceType.objects.get(entity=x.a, code="tax_clearance")
    old = VaultDocument(entity=x.a, title="ACF ancienne", type=t, issued_on=timezone.localdate() - dt.timedelta(90))
    s.vault_rules(old, True)
    old.save()
    good = VaultDocument(entity=x.a, title="ACF", type=t, issued_on=timezone.localdate())
    s.vault_rules(good, True)
    good.save()
    assert good.expires_on == s.add_months(timezone.localdate(), 3)
    b = go(make_bid(x), x)
    assert b.pieces.get(type=t).vault == good
    assert not b.pieces.filter(type__category="works").exists()
    assert b.pieces.get(type=t).due_on == b.notice.deadline.date() - dt.timedelta(days=10)
    n = b.pieces.count()
    s.fill_file(b, x.manager)
    assert b.pieces.count() == n                                             # filling twice adds nothing


def test_rg06_a_document_needs_a_file_still_valid_and_another_reader(x):
    b = go(make_bid(x), x)
    p = b.pieces.first()
    refused("RG06", w.piece_flow.run, p, "ready", actor=x.manager)
    p.vault = VaultDocument.objects.create(entity=x.a, title="Périmé", expires_on=timezone.localdate())
    p.save()
    refused("RG06", w.piece_flow.run, p, "ready", actor=x.manager)
    p.vault = None
    p.save()
    attach(p, x)
    p = w.piece_flow.run(p, "ready", actor=x.manager)
    refused("RG06", w.piece_flow.run, p, "approve", actor=x.manager)
    assert w.piece_flow.run(p, "approve", actor=x.boss).status == "approved"


def test_rg07_completeness_bond_and_group(x):
    b = go(make_bid(x, notice=notice(x, bid_bond=D(500000))), x)
    assert any("Bid bond" in g or "aution" in g for g in s.missing(b))
    refused("RG07", w.bid_flow.run, b, "ready", actor=x.manager)
    b = complete(b, x)
    need = b.notice.deadline.date() + dt.timedelta(days=90 + 30)
    g = Guarantee(entity=x.a, kind="bid", bid=b, bank="Banque", reference="C1", amount=D(500000),
                  issued_on=timezone.localdate(), expires_on=need - dt.timedelta(days=1))
    s.guarantee_rules(g, True)
    g.save()
    w.guarantee_flow.run(g, "issue", actor=x.manager)
    assert len(s.missing(b)) == 1                                            # one day too short
    Guarantee.objects.filter(pk=g.pk).update(expires_on=need)
    assert s.missing(b) == []
    s.Partner.objects.create(entity=x.a, bid=b, role="leader", share=60)
    assert len(s.missing(b)) == 1
    s.Partner.objects.create(entity=x.a, bid=b, role="member", share=40)
    b = w.bid_flow.run(b, "ready", actor=x.manager)
    refused("RG07", line, b, x)                                              # frozen until it is reopened


def test_rg08_totals_and_minimum_margin(x):
    b = make_bid(x, overhead_rate=D(10), discount_rate=D(2), tax_rate=D("19.25"))
    line(b, x, cost=100, price=150, qty=10)
    b.refresh_from_db()
    assert (b.total_cost, b.total, b.total_incl) == (D("1100.00"), D("1470.00"), D("1752.98"))
    assert b.margin_rate == D("25.17")
    s.apply_margin(b, x.manager, {"margin_rate": "20"})
    assert b.prices.get().unit_price == D("137.50")


def test_rg08_a_low_margin_is_accepted_by_a_decision_maker(x):
    b = go(make_bid(x), x)
    complete(b, x)
    b.prices.all().delete()
    line(b, x, cost=100, price=101)
    writer = holder(PositionFactory(unit=x.unit), f"{M}.view_bid", f"{M}.change_bid")
    refused("RG08", w.bid_flow.run, b, "ready", actor=writer, data={"reason": "Prix d'appel"})
    refused("RG08", w.bid_flow.run, b, "ready", actor=x.boss)
    assert w.bid_flow.run(b, "ready", actor=x.boss, data={"reason": "Prix d'appel"}).margin_reason == "Prix d'appel"


def test_rg09_partners(x):
    b = make_bid(x)
    refused("RG09", s.partner_rules, s.Partner(entity=x.a, bid=b, share=101), True)
    refused("RG09", s.partner_rules, s.Partner(entity=x.a, bid=b, role="subcontractor", share=10), True)


def test_rg10_guarantees(x):
    b = make_bid(x)
    refused("RG10", s.guarantee_rules, Guarantee(entity=x.a, kind="performance", bid=b, amount=D(1)), True)
    c = contract(x)
    g = Guarantee.objects.create(entity=x.a, kind="performance", contract=c, bank="B", reference="P",
                                 amount=D(60000), issued_on=timezone.localdate(),
                                 expires_on=timezone.localdate() + dt.timedelta(days=400))
    refused("RG10", w.guarantee_flow.run, g, "issue", actor=x.manager)       # 6 %, maximum 5 %
    Guarantee.objects.filter(pk=g.pk).update(amount=D(50000))
    assert w.guarantee_flow.run(g, "issue", actor=x.manager).status == "issued"


def test_rg11_deposit_before_the_deadline_with_its_proof(x):
    b = complete(go(make_bid(x), x), x)
    b = w.bid_flow.run(b, "ready", actor=x.manager)
    refused("RG11", w.bid_flow.run, b, "submit", actor=x.manager, data={"receipt": ""})
    refused("RG11", w.bid_flow.run, b, "submit", actor=x.manager, data={"receipt": "R"})    # no proof attached
    attach(b, x, "recepisse.pdf")
    Notice.objects.filter(pk=b.notice_id).update(deadline=timezone.now() - dt.timedelta(minutes=30))
    refused("RG11", w.bid_flow.run, b, "submit", actor=x.manager, data={"receipt": "R"})
    at = timezone.localtime(timezone.now() - dt.timedelta(hours=1))
    b = w.bid_flow.run(b, "submit", actor=x.manager, data={"receipt": "R", "submitted_at": f"{at:%d/%m/%Y %H:%M}"})
    assert b.status == "submitted" and b.receipt == "R"


def test_rg12_working_days_and_appeal_limits(x):
    PublicHoliday.objects.filter(entity=x.a).delete()
    PublicHoliday.objects.create(entity=x.a, name="Fête", date=dt.date(2020, 1, 5), yearly=True)
    monday = dt.date(2027, 1, 4)
    assert s.working_days(monday, 5, x.a.pk) == dt.date(2027, 1, 11)         # careful: Saturday counts, 5th is off
    assert s.working_days(monday, -5, x.a.pk) == dt.date(2026, 12, 28)       # careful: Saturday does not
    set_setting(M, "working_days", "mon_fri", target_id=x.a.pk, actor=x.manager)
    assert s.working_days(monday, 5, x.a.pk) == dt.date(2027, 1, 12)
    b = submitted(x)
    a = Appeal(entity=x.a, bid=b, stage="result", title="Recours", facts="Critère non annoncé", created_by=x.manager)
    refused("RG12", s.appeal_rules, a, True)
    b = w.bid_flow.run(b, "lose", actor=x.manager, data={
        "loss_reason_id": LossReason.objects.get(entity=x.a, code="price").pk})
    a.bid = b
    s.appeal_rules(a, True)
    a.save()
    assert a.limit_on == s.working_days(timezone.localdate(), 5, x.a.pk)
    a = w.appeal_flow.run(a, "send", actor=x.manager, data={"sent_on": str(a.limit_on + dt.timedelta(days=1))})
    assert a.late


def test_rg13_a_loss_needs_a_reason_and_a_win_opens_the_contract(x):
    b = submitted(x)
    refused("RG13", w.bid_flow.run, b, "lose", actor=x.manager)
    b = w.bid_flow.run(b, "win", actor=x.manager)
    c = b.contracts.get()
    assert (c.amount, c.current_amount, c.status, c.retention_rate) == (b.total_incl, b.total_incl, "awarded", 10)
    assert c.number.startswith("MAR-")


def contract(x, **kw):
    kw.setdefault("amount", D(1000000))
    kw.setdefault("duration_days", 60)
    c = Contract(entity=x.a, title="Réseau", buyer=x.buyer, rules=x.rules, created_by=x.manager, **kw)
    s.contract_rules(c, True)
    c.save()
    return c


def order(c, x, kind, day):
    o = ServiceOrder(entity=x.a, contract=Contract.objects.get(pk=c.pk), kind=kind, effective_on=day,
                     created_by=x.manager)
    s.order_rules(o, True)
    o.save()
    c.refresh_from_db()


def test_rg14_rg15_end_of_the_contract(x):
    refused("RG14", contract, x, advance_rate=D(41))
    c, day = contract(x, advance_rate=D(40)), dt.date(2027, 1, 10)
    refused("RG15", order, c, x, "suspend", day)
    order(c, x, "start", day)
    assert (c.status, c.end_on) == ("running", day + dt.timedelta(days=60))
    order(c, x, "suspend", dt.date(2027, 2, 1))
    refused("RG15", order, c, x, "resume", dt.date(2027, 1, 20))
    order(c, x, "resume", dt.date(2027, 2, 11))
    a = Amendment.objects.create(entity=x.a, contract=c, title="Avenant 1", amount_change=D(200000), days_change=15)
    c.refresh_from_db()
    assert (c.current_amount, c.end_on) == (D(1000000), day + dt.timedelta(days=70))      # not signed: no effect
    a.signed_on = dt.date(2027, 2, 15)
    a.save()
    c.refresh_from_db()
    assert (c.current_amount, c.end_on) == (D(1200000), day + dt.timedelta(days=85))


def statement(c, x, gross, **kw):
    st = Statement(entity=x.a, contract=Contract.objects.get(pk=c.pk), gross=D(gross), period_end=dt.date(2027, 3, 1),
                   created_by=x.manager, **kw)
    s.statement_rules(st, True)
    st.save()
    return st


def test_rg16_statements_advance_retention_and_penalties(x):
    c = contract(x, advance_rate=D(20), retention_rate=D(10))
    refused("RG16", statement, c, x, 200001, is_advance=True)
    assert statement(c, x, 200000, is_advance=True).net == 200000
    refused("RG16", statement, c, x, 100000)                                 # not started
    order(c, x, "start", dt.date(2027, 1, 10))
    st = statement(c, x, 400000)
    assert (st.retention, st.advance_recovered, st.net) == (40000, 0, 360000)
    st = statement(c, x, 200000)                                             # 60 % done: half of the advance
    assert (st.advance_recovered, st.net) == (100000, 80000)
    st = statement(c, x, 400000, penalties=D(100000))                        # 100 % done: the rest
    assert (st.advance_recovered, st.net) == (100000, 160000)
    refused("RG16", statement, c, x, 1)
    assert s.retained(c) == 100000


def test_rg16_penalties_follow_the_two_rates_and_the_maximum(x):
    c = contract(x)
    assert s.penalty(c, 30) == D("15000.00") and s.penalty(c, 40) == D("25000.00")
    assert s.penalty(c, 400) == D("100000.00") and s.penalty(c, 0) == 0


def accept(c, x, kind, day, **kw):
    a = Acceptance(entity=x.a, contract=Contract.objects.get(pk=c.pk), kind=kind, held_on=day, created_by=x.manager,
                   **kw)
    s.acceptance_rules(a, True)
    a.save()
    c.refresh_from_db()
    return a


def test_rg17_acceptances(x):
    c = contract(x)
    refused("RG17", accept, c, x, "final", dt.date(2027, 3, 1))
    order(c, x, "start", dt.date(2027, 1, 10))
    a = accept(c, x, "provisional", dt.date(2027, 3, 1), reserves="Étiquetage")
    assert (c.status, c.provisional_on) == ("provisional", dt.date(2027, 3, 1))
    refused("RG17", accept, c, x, "final", dt.date(2027, 12, 1))
    refused("RG17", accept, c, x, "final", dt.date(2028, 3, 1))
    a.lifted_on = dt.date(2027, 4, 1)
    s.acceptance_rules(a, False)
    a.save()
    accept(c, x, "final", dt.date(2028, 3, 1))
    assert c.status == "closed"


def test_rg18_import_of_notices_and_prices(x):
    text = ("Référence;Objet;Date limite;Catégorie;Montant estimé\n"
            "10/AO;Travaux de voirie;15/03/2030 10:00;Travaux;12 500 000\n"
            "11/AO;Serveurs;illisible;Fournitures;5\n10/AO;Travaux;15/03/2030;Travaux;1\n")
    refused("RG18", s.import_notices, x.buyer, x.manager, {})
    s.attach(x.buyer, x.manager, "avis.csv", text.encode("cp1252"), "text/csv")
    s.import_notices(x.buyer, x.manager, {"dry_run": True})
    assert not Notice.objects.exists()
    r = list(s.import_notices(x.buyer, x.manager, {}).values())
    n = Notice.objects.get()
    assert r[:2] == [1, 1] and "3" in r[2]
    assert (n.reference, n.category, n.amount, n.number[:4]) == ("10/AO", "works", D(12500000), "AVI-")
    b = make_bid(x, notice=n)
    import openpyxl
    book, out = openpyxl.Workbook(), io.BytesIO()
    for row in (["Devis"], ["N°", "Désignation", "Unité", "Quantité", "Prix unitaire"], [None, "LOT TERRASSEMENT"],
                ["101", "Déblais", "m3", 120.5, 2500], ["102", "Remblais", "m3", "80,25", 3000]):
        book.active.append(row)
    book.save(out)
    s.attach(b, x.manager, "dqe.xlsx", out.getvalue(), "application/octet-stream")
    s.import_prices(b, x.manager, {})
    s.import_prices(b, x.manager, {})                                        # the same numbers are updated
    assert b.prices.count() == 2 and Bid.objects.get(pk=b.pk).total == D("542000.00")


def test_f06_package_with_three_envelopes(x):
    b = complete(go(make_bid(x), x), x)
    r = s.build_package(b, x.manager)
    a = RecordAttachment.objects.get(name=r["file"])
    names = zipfile.ZipFile(io.BytesIO(s.read_file(a))).namelist()
    assert {n[0] for n in names} == {"1", "2", "3"} and len(names) == b.pieces.count() + 1


def test_daily_alerts_once_a_week(x):
    today = timezone.localdate()
    VaultDocument.objects.create(entity=x.a, title="CNPS", owner=x.boss, expires_on=today + dt.timedelta(days=5))
    n = notice(x, ref="9")
    Notice.objects.filter(pk=n.pk).update(deadline=timezone.now() - dt.timedelta(days=2))
    assert s.daily(x.a.pk) == {"closed": 1, "alerts": 1}
    assert s.daily(x.a.pk)["alerts"] == 0
    assert s.daily(x.a.pk, today + dt.timedelta(days=7))["alerts"] == 1


def test_api_journey_rights_and_screens(x):
    api = client(x.manager)
    r = api.post(f"/api/v1/{M}/notices", {"entity_id": x.a.pk, "buyer_id": x.buyer.pk, "reference": "77", "title": "T",
                                         "deadline": (timezone.now() + dt.timedelta(days=20)).isoformat()},
                 content_type="application/json")
    assert r.status_code == 201, r.content
    n = r.json()
    r = api.post(f"/api/v1/{M}/notices/{n['id']}/answer", {}, content_type="application/json")
    assert r.status_code == 200, r.content
    b = Bid.objects.get(notice_id=n["id"])
    assert r.json()["result"]["open"] == f"/apps/{M}/bids/{b.pk}" and b.number.startswith("REP-")
    assert api.post(f"/api/v1/{M}/bids/{b.pk}/lose", {}, content_type="application/json").status_code in (400, 409)
    reader = client(holder(PositionFactory(unit=x.unit), f"{M}.view_bid", f"{M}.view_notice"))
    assert reader.post(f"/api/v1/{M}/bids/{b.pk}/no-go", {"reason": "x"},
                       content_type="application/json").status_code == 403
    assert reader.post(f"/api/v1/{M}/notices/{n['id']}/answer", {}, content_type="application/json").status_code == 403
    assert api.get(f"/api/v1/{M}/_dashboard?entity={x.a.pk}").status_code == 200


def test_children_of_another_entity_are_refused(x):
    other = Buyer.objects.create(entity=x.b, name="Autre")
    r = client(x.manager).post(f"/api/v1/{M}/notices", {
        "entity_id": x.a.pk, "buyer_id": other.pk, "reference": "1", "title": "T",
        "deadline": "2030-01-01T10:00:00Z"}, content_type="application/json")
    assert r.status_code in (400, 422)


def test_ai_tools_follow_the_rights(x):
    from modules.ai_assistant.module_tools.public_tenders import public_tenders_bid, public_tenders_list
    b = go(make_bid(x), x)
    found = public_tenders_list(user=x.manager, entity_id=x.a.pk, query="informatique")["notices"]
    assert found[0]["id"] == b.notice_id
    assert public_tenders_bid(user=x.manager, entity_id=x.a.pk, bid_id=b.pk)["missing_before_deposit"]
    reader = holder(PositionFactory(unit=x.unit), f"{M}.view_bid")
    seen = public_tenders_bid(user=reader, entity_id=x.a.pk, bid_id=b.pk)
    assert "price" not in seen and "documents" not in seen
    assert "error" in public_tenders_bid(user=x.nobody, entity_id=x.a.pk, bid_id=b.pk)
