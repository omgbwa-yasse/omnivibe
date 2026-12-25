"""Rules RG01–RG07 of the AML pack, separation of duties, API rights, isolation and defaults."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from country_packs.compliance_aml import services as s
from country_packs.compliance_aml.models import Alert, CustomerDueDiligence, Watchlist, WatchlistEntry
from omni.sector import RuleError
from omni.testing import EntityFactory, PositionFactory, UnitFactory, contact, holder

P = "compliance_aml"
DAY = dt.date(2026, 12, 1)


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    a, b = EntityFactory(name="Agence A"), EntityFactory(name="Agence B")
    unit = UnitFactory(entity=a)
    analyst = holder(PositionFactory(unit=unit), f"{P}.view_alert", f"{P}.review_alert", f"{P}.report_alert")
    officer = holder(PositionFactory(unit=unit), f"{P}.view_alert", f"{P}.review_alert", f"{P}.report_alert")
    teller = holder(PositionFactory(unit=unit))
    sanctions = Watchlist.objects.create(entity=a, code="un", name="ONU", kind="sanctions")
    WatchlistEntry.objects.create(entity=a, watchlist=sanctions, name="Ivan Petrovitch Drago", aliases=["I. Drago"])
    pep = Watchlist.objects.create(entity=a, code="pep", name="PPE", kind="pep")
    WatchlistEntry.objects.create(entity=a, watchlist=pep, name="Paul Ministre")
    alice = contact(a, "Alice Ngo", kind="person")
    CustomerDueDiligence.objects.create(entity=a, contact=alice, level="standard",
                                        id_document_expires_on=dt.date(2030, 1, 1))
    return type("W", (), dict(a=a, b=b, analyst=analyst, officer=officer, teller=teller, alice=alice))


def login(api, user):
    from rest_framework.authtoken.models import Token
    api.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.get_or_create(user=user)[0].key}")


def check(w, name, amount, who=None, cash=True, on=DAY):
    return s.check_operation(entity_id=w.a.pk, contact_id=(who or w.alice).pk, contact_name=name,
                             amount=Decimal(amount), currency="XAF", is_cash=cash, on=on)


def test_defaults_idempotent(w):
    assert Watchlist.objects.filter(entity=w.a, code="internal").exists()   # installed at entity creation
    assert s.install_defaults(w.a) == 0


def test_rg01_sanctions_match_blocks_even_with_word_order_and_accents(w):
    drago = contact(w.a, "Drago Ivan Pétrovitch", kind="person")
    CustomerDueDiligence.objects.create(entity=w.a, contact=drago, level="enhanced")
    r = check(w, "Drago Ivan Pétrovitch", "1000", who=drago)
    assert r["allowed"] is False and "RG01" in r["reasons"]
    assert Alert.objects.get(number=r["alerts"][0]).kind == "sanctions"


def test_clean_customer_passes(w):
    r = check(w, "Alice Ngo", "50000")
    assert r == {**r, "allowed": True, "reasons": [], "alerts": []}


def test_rg02_rg05_pep_needs_enhanced_due_diligence(w):
    paul = contact(w.a, "Paul Ministre", kind="person")
    CustomerDueDiligence.objects.create(entity=w.a, contact=paul, level="standard")
    r = check(w, "Paul Ministre", "10000", who=paul)
    assert r["required_kyc"] == "enhanced" and r["allowed"] is False and "RG05" in r["reasons"]
    assert set(Alert.objects.values_list("kind", flat=True)) == {"pep", "kyc"}


def test_rg05_unknown_customer_or_expired_document_blocked(w):
    bob = contact(w.a, "Bob Inconnu", kind="person")
    assert check(w, "Bob Inconnu", "1000", who=bob)["allowed"] is False
    CustomerDueDiligence.objects.filter(contact=w.alice).update(id_document_expires_on=dt.date(2026, 1, 1))
    assert check(w, "Alice Ngo", "1000")["allowed"] is False


def test_rg03_cash_threshold_alert_does_not_block(w):
    CustomerDueDiligence.objects.filter(contact=w.alice).update(level="enhanced")
    r = check(w, "Alice Ngo", "5000000")
    assert r["allowed"] is True and r["reasons"] == ["RG03"]
    assert check(w, "Alice Ngo", "5000000", cash=False)["reasons"] == []


def test_rg04_structuring_detected_in_window_only(w):
    CustomerDueDiligence.objects.filter(contact=w.alice).update(level="enhanced")
    check(w, "Alice Ngo", "2400000", on=DAY - dt.timedelta(days=20))          # outside the 7-day window
    assert check(w, "Alice Ngo", "2400000", on=DAY - dt.timedelta(days=2))["reasons"] == []
    r = check(w, "Alice Ngo", "2400000", on=DAY)
    assert r["reasons"] == ["RG04"]


def test_alert_lifecycle_and_separation_of_duties(w):
    alert = Alert.objects.get(number=check(w, "Bob", "1", who=contact(w.a, "Bob", kind="person"))["alerts"][0])
    s.start_review(alert, actor=w.analyst)
    with pytest.raises(RuleError):                                # RG07 reviewer cannot decide
        s.report(alert, actor=w.analyst, decision_note="Suspect")
    with pytest.raises(RuleError):                                # RG06 decision must be justified
        s.report(alert, actor=w.officer, decision_note=" ")
    s.report(alert, actor=w.officer, decision_note="Fonds d'origine inconnue", report_reference="DS-1")
    alert.refresh_from_db()
    assert alert.state == "reported" and alert.report_reference == "DS-1"


def test_api_rights_and_isolation(w):
    alert = Alert.objects.get(number=check(w, "Bob", "1", who=contact(w.a, "Bob", kind="person"))["alerts"][0])
    api = APIClient()
    login(api, w.teller)                                  # no right: sees nothing
    assert api.get(f"/api/v1/{P}/alerts").json()["total"] == 0
    assert api.post(f"/api/v1/{P}/alerts/{alert.pk}/review", {}, format="json").status_code == 403
    login(api, w.analyst)
    assert api.get(f"/api/v1/{P}/alerts").json()["total"] == 1
    assert api.patch(f"/api/v1/{P}/alerts/{alert.pk}", {"state": "dismissed"}, format="json").status_code == 403
    assert api.post(f"/api/v1/{P}/alerts/{alert.pk}/review", {}, format="json").json()["state"] == "reviewing"
    outsider = holder(PositionFactory(unit=UnitFactory(entity=w.b)), f"{P}.view_alert")
    login(api, outsider)
    assert api.get(f"/api/v1/{P}/alerts/{alert.pk}").status_code == 404


def test_screens_schema(db):
    from omni.vertical_testing import world
    w = world("compliance_aml", extra=("compliance_aml.view_alert", "compliance_aml.review_alert",
                                       "compliance_aml.report_alert", "compliance_aml.view_watchlist",
                                       "compliance_aml.manage_watchlist", "compliance_aml.manage_customer"))
    d = w.api.get("/api/v1/compliance_aml/_schema").json()
    alerts = next(r for r in d["resources"] if r["model"] == "Alert")
    assert {a["name"] for a in alerts["actions"]} == {"review", "report", "dismiss"}
    assert alerts["deletable"] is False and not any(f["writable"] for f in alerts["fields"])
    assert w.api_nobody.get("/api/v1/compliance_aml/_schema").status_code == 403
    for r in d["resources"]:
        assert w.api.get(f"/api/v1/{r['endpoint']}?entity={w.a.pk}&ordering=-id").status_code == 200, r["endpoint"]


# ── v0.2 ────────────────────────────────────────────────────────────────────────────────────────
def _boss():
    from omni.testing import UserFactory
    return UserFactory(is_superuser=True)


def test_rg09_high_risk_country_alert_and_enhanced_level(w):
    from country_packs.compliance_aml.models import CountryRisk
    CountryRisk.objects.create(entity=w.a, country="KP", level="high")
    cdd = CustomerDueDiligence.objects.get(contact=w.alice)
    cdd.country = "KP"
    cdd.save()
    r = check(w, "Alice Ngo", "10000")
    assert not r["allowed"] and Alert.objects.filter(number__in=r["alerts"], kind="country").exists()
    assert s.country_level(w.a.pk, "kp") == "high" and s.country_level(w.a.pk, "FR") == ""


def test_rg10_rating_review_period_and_overdue(w):
    from omni.vertical import add_months
    boss = _boss()
    cdd = CustomerDueDiligence.objects.get(contact=w.alice)
    cdd.cash_intensive, cdd.non_face_to_face = True, True
    cdd = s.rate_customer(cdd, actor=boss)
    assert (cdd.score, cdd.risk) == (35, "medium")
    assert cdd.next_review_on == add_months(cdd.verified_on, 24)
    cdd.is_pep = True
    with pytest.raises(RuleError, match="RG10"):
        s.rate_customer(cdd, actor=boss)                                   # enhanced needs origin + owners
    cdd.funds_origin, cdd.beneficial_owners = "Salaire", "Elle-même"
    cdd = s.rate_customer(cdd, actor=boss)
    assert cdd.risk == "high" and cdd.level == "enhanced"
    later = cdd.next_review_on + dt.timedelta(days=1)
    assert s.reviews_due(entity_id=w.a.pk, on=later)[0]["overdue"]


def test_rg11_declaration_batch_four_eyes(w):
    from country_packs.compliance_aml.models import DeclarationBatch
    check(w, "Alice Ngo", "6000000")                                        # above the cash threshold
    preparer, other = _boss(), _boss()
    b = DeclarationBatch.objects.create(entity=w.a, start=DAY, end=DAY, created_by=preparer)
    b = s.prepare_batch(b, actor=preparer)
    assert b.count == 1 and b.total == Decimal("6000000") and b.number
    with pytest.raises(RuleError, match="RG07"):
        s.submit_batch(b, actor=preparer, reference="X")
    with pytest.raises(RuleError, match="RG11"):
        s.submit_batch(b, actor=other)
    assert s.submit_batch(b, actor=other, reference="ANIF-1").state == "submitted"
    b2 = s.prepare_batch(DeclarationBatch.objects.create(entity=w.a, start=DAY, end=DAY, created_by=preparer),
                         actor=preparer)
    assert b2.count == 0                                                    # already declared
