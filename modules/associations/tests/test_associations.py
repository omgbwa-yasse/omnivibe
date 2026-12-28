"""Module 146: members per kind, dues and arrears, assemblies (notice, quorum, proxies, majority), elections,
solidarity, remittance, political investitures, contract."""

import datetime as dt
from decimal import Decimal

import pytest
from django.utils import timezone

from modules.associations import services as s
from modules.associations.models import (
    AidKind,
    Association,
    AssociationType,
    Candidacy,
    CashEntry,
    DuesCall,
    DuesLine,
    DuesScale,
    Election,
    Investiture,
    Mandate,
    Meeting,
    MeetingAttendance,
    Member,
    MemberCategory,
    Office,
    Organ,
    Payment,
    Resolution,
    Section,
    SolidarityRequest,
)
from modules.associations.workflows import (
    aid_flow,
    association_flow,
    call_flow,
    election_flow,
    meeting_flow,
    member_flow,
)
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_dashboard, assert_defaults_idempotent, world

D = Decimal


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("associations")
    w.today = timezone.localdate()
    w.cat = MemberCategory.objects.get(entity=w.a, code="actif")
    w.assoc = Association.objects.create(entity=w.a, code="ADQ", name="Association des cadres de Bonamoussadi",
                                         type=AssociationType.objects.get(entity=w.a, code="quartier"))
    w.root = Section.objects.create(entity=w.a, association=w.assoc, code="NAT", name="Bureau central")
    w.local = Section.objects.create(entity=w.a, association=w.assoc, code="BLOC-A", name="Bloc A", parent=w.root,
                                     remittance_rate=D("20"))
    w.ag = Organ.objects.create(entity=w.a, association=w.assoc, kind="assembly", name="Assemblée générale")
    return w


def member(w, name, admit=True, **kw):
    kw.setdefault("area", "Bonamoussadi")
    m = Member(entity=w.a, association=w.assoc, contact=contact(w.a, name, kind="person"), category=w.cat,
               applied_on=w.today, section=kw.pop("section", w.local), **kw)
    s.validate_member(m)
    m.save()
    if admit:
        m = member_flow.run(m, "admit", actor=w.manager)
        Member.objects.filter(pk=m.pk).update(admitted_on=w.today - dt.timedelta(days=400))
        m.refresh_from_db()
    return m


def test_contract_and_defaults(w):
    assert_contract("associations")
    assert_defaults_idempotent("associations", w.a)
    assert_dashboard("associations")


def test_rg01_activation_needs_the_declaration_receipt(w):
    with pytest.raises(Exception, match="RG01"):
        association_flow.run(w.assoc, "activate", actor=w.manager)
    Association.objects.filter(pk=w.assoc.pk).update(receipt_number="0123/RDA/J06/BAPP", declared_on=w.today)
    assert association_flow.run(w.assoc, "activate", actor=w.manager).status == "active"


def test_rg02_fields_required_by_the_kind_and_admission(w):
    with pytest.raises(Exception, match="RG02"):
        member(w, "Paul Ekwalla", area="")
    m = member(w, "Paul Ekwalla")
    assert m.number.startswith("ADH-") and m.card_valid_until > w.today
    assert s.membership_card(m)["holder"] == "Paul Ekwalla"


def test_dues_call_payments_and_arrears(w):
    jean, paul = member(w, "Jean Ndi"), member(w, "Paul Abena")
    DuesScale.objects.create(entity=w.a, association=w.assoc, category=w.cat, period="yearly", amount=D("12000"),
                             valid_from=w.today - dt.timedelta(days=30))
    call = DuesCall.objects.create(entity=w.a, association=w.assoc, period="yearly", label="Cotisation annuelle",
                                   period_start=w.today, due_date=w.today - dt.timedelta(days=60))
    call = call_flow.run(call, "issue", actor=w.manager)
    assert call.expected == D("24000") and call.lines.count() == 2
    line = DuesLine.objects.get(call=call, member=jean)
    pay = Payment(entity=w.a, association=w.assoc, member=jean, line=line, date=w.today, amount=D("12000"))
    s.validate_payment(pay)
    pay.save()
    assert DuesLine.objects.get(pk=line.pk).status == "paid"
    assert DuesCall.objects.get(pk=call.pk).collected == D("12000")
    assert CashEntry.objects.get(payment=pay).section_id == w.local.pk
    assert s.is_up_to_date(jean) and not s.is_up_to_date(paul)
    with pytest.raises(Exception, match="RG08"):
        p = Payment(entity=w.a, association=w.assoc, member=jean, line=line, date=w.today, amount=D("1"))
        s.validate_payment(p)
    # RG15 remittance of 20 % to the parent section
    out = s.compute_remittance(w.local, w.manager, {"period_start": (w.today - dt.timedelta(days=5)).isoformat(),
                                                    "period_end": w.today.isoformat()})
    assert out["amount"] == "2400"


def test_assembly_notice_quorum_proxy_and_majority(w):
    voters = [member(w, n) for n in ("A Un", "B Deux", "C Trois", "D Quatre")]
    mt = Meeting.objects.create(entity=w.a, association=w.assoc, organ=w.ag, title="AG ordinaire",
                                starts_at=timezone.now() + dt.timedelta(days=3), agenda="1. Rapport moral")
    with pytest.raises(Exception, match="RG09"):
        meeting_flow.run(mt, "convene", actor=w.manager)       # 15 days of notice
    Meeting.objects.filter(pk=mt.pk).update(starts_at=timezone.now() + dt.timedelta(days=20))
    mt = meeting_flow.run(mt, "convene", actor=w.manager)
    att = MeetingAttendance(entity=w.a, meeting=mt, member=voters[0])
    s.validate_attendance(att)
    att.save()
    with pytest.raises(Exception, match="RG09"):
        meeting_flow.run(mt, "open", actor=w.manager)          # 1 of 4 < 50 %
    proxy = MeetingAttendance(entity=w.a, meeting=mt, member=voters[1], proxy=voters[0])
    s.validate_attendance(proxy)
    proxy.save()
    with pytest.raises(Exception, match="RG10"):                # one proxy at most (P06)
        s.validate_attendance(MeetingAttendance(entity=w.a, meeting=mt, member=voters[2], proxy=voters[0]))
    mt = meeting_flow.run(mt, "open", actor=w.manager)
    assert mt.quorum_met and mt.represented == 2 and mt.voters == 4
    r = Resolution(entity=w.a, meeting=mt, title="Modification des statuts", majority="two_thirds",
                   votes_for=1, votes_against=1)
    s.validate_resolution(r)
    assert not r.adopted
    with pytest.raises(Exception, match="RG11"):
        meeting_flow.run(mt, "close", actor=w.manager)
    Meeting.objects.filter(pk=mt.pk).update(minutes="PV de l'AG")
    assert meeting_flow.run(mt, "close", actor=w.manager).status == "closed"


def test_election_creates_mandates(w):
    a, b = member(w, "Alice Mvondo"), member(w, "Bruno Essomba")
    board = Organ.objects.create(entity=w.a, association=w.assoc, kind="board", name="Bureau exécutif")
    pres = Office.objects.get(entity=w.a, code="president")
    el = Election.objects.create(entity=w.a, association=w.assoc, organ=board, title="Renouvellement", date=w.today)
    for m, votes in ((a, 30), (b, 12)):
        c = Candidacy(entity=w.a, election=el, office=pres, member=m, votes=votes)
        s.validate_candidacy(c)
        c.save()
    election_flow.run(el, "start_vote", actor=w.manager)
    election_flow.run(el, "proclaim", actor=w.manager)
    mandate = Mandate.objects.get(organ=board, office=pres)
    assert mandate.member_id == a.pk and mandate.end > w.today
    assert s.membership_card(a)["offices"] == ["Président — Bureau exécutif"]


def test_rg13_solidarity_rules_and_payment(w):
    m = member(w, "Esther Ngo")
    kind = AidKind.objects.get(entity=w.a, code="mariage")
    r = SolidarityRequest(entity=w.a, member=m, kind=kind, event_date=w.today)
    s.validate_aid(r)
    r.save()
    aid_flow.run(r, "approve", actor=w.manager)
    r = aid_flow.run(SolidarityRequest.objects.get(pk=r.pk), "pay", actor=w.manager)
    assert r.amount_granted == D("50000")
    assert CashEntry.objects.filter(kind="expense", category="Solidarité").exists()
    with pytest.raises(Exception, match="RG13"):                # once a year for a marriage
        s.validate_aid(SolidarityRequest(entity=w.a, member=m, kind=kind, event_date=w.today))
    young = member(w, "Junior Ngo")
    Member.objects.filter(pk=young.pk).update(admitted_on=w.today)
    young.refresh_from_db()
    with pytest.raises(Exception, match="RG13"):                # waiting period P08
        s.validate_aid(SolidarityRequest(entity=w.a, member=young, kind=kind, event_date=w.today))


def test_rg18_political_party_investitures(w):
    with pytest.raises(Exception, match="RG18"):
        s.validate_investiture(Investiture(entity=w.a, association=w.assoc, member=member(w, "X Y"),
                                           ballot="municipal", year=2026, constituency="Douala 1er"))
    party = Association.objects.create(entity=w.a, code="PRC", name="Parti du renouveau citoyen",
                                       type=AssociationType.objects.get(entity=w.a, code="parti"), legal_form="party")
    m = Member(entity=w.a, association=party, contact=contact(w.a, "Marie Ebongue", kind="person"),
               category=MemberCategory.objects.get(entity=w.a, code="militant"), applied_on=w.today)
    m.save()
    m = member_flow.run(m, "admit", actor=w.manager)
    first = Investiture(entity=w.a, association=party, member=m, ballot="municipal", year=2026,
                        constituency="Douala 1er", list_position=1)
    s.validate_investiture(first)
    first.save()
    assert s.lists_by_constituency(party)["lists"]["Municipal 2026 — Douala 1er"][0]["candidate"] == "Marie Ebongue"


def test_api_and_isolation(w):
    body = {"entity_id": w.a.pk, "association_id": w.assoc.pk, "contact_id": contact(w.a, "Api Membre", kind="person").pk,
            "category_id": w.cat.pk, "applied_on": w.today.isoformat(), "area": "Makepe"}
    r = w.api.post("/api/v1/associations/members", body, format="json")
    assert r.status_code == 201, r.content
    assert w.api_b.get("/api/v1/associations/members").json()["total"] == 0
