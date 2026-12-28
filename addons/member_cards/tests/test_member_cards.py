"""Member cards add-on: eligibility per source, replacement, batch, rendering with QR code, public check."""

import datetime as dt

import pytest
from django.test import Client
from django.utils import timezone

from addons.member_cards import services as s
from addons.member_cards.models import Card, CardTemplate
from addons.member_cards.workflows import card_flow
from modules.associations.models import Association, AssociationType, Member, MemberCategory
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, world


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("member_cards", extra=("associations",))
    from modules.associations import defaults

    defaults.install(w.a)
    w.assoc = Association.objects.create(entity=w.a, code="AMC", name="Amicale des médecins du Littoral",
                                         acronym="AML", type=AssociationType.objects.get(entity=w.a, code="amicale"))
    w.m = Member.objects.create(entity=w.a, association=w.assoc, contact=contact(w.a, "Dr Alice Ndoumbe", kind="person"),
                                category=MemberCategory.objects.get(entity=w.a, code="actif"),
                                applied_on=timezone.localdate())
    w.tpl = CardTemplate.objects.get(entity=w.a, code="association")
    return w


def test_contract_and_defaults(w):
    assert_contract("member_cards")
    assert_defaults_idempotent("member_cards", w.a)


def test_rg02_only_an_active_member_gets_a_card_and_rg03_replacement(w):
    with pytest.raises(Exception, match="RG02"):
        s.issue(template=w.tpl, record_ref=w.m.pk, actor=w.manager)
    Member.objects.filter(pk=w.m.pk).update(status="active", number="ADH-1")
    first = s.issue(template=w.tpl, record_ref=w.m.pk, actor=w.manager)
    assert first.holder == "Dr Alice Ndoumbe" and first.organisation == "Amicale des médecins du Littoral"
    assert first.number.startswith("CRT-") and first.valid_until > timezone.localdate()
    second = s.issue(template=w.tpl, record_ref=w.m.pk, actor=w.manager)
    assert Card.objects.get(pk=first.pk).status == "replaced" and second.status == "issued"


def test_batch_render_and_public_check(w):
    Member.objects.filter(pk=w.m.pk).update(status="active", number="ADH-1")
    assert s.issue_batch(w.tpl, w.manager, {})["issued"] == 1
    card = Card.objects.get(template=w.tpl, status="issued")
    out = s.render(card)
    assert "Dr Alice Ndoumbe" in out["front_svg"] and "<rect" in out["front_svg"]
    r = Client().get(f"/api/v1/member_cards/verify/{card.token}")
    assert r.status_code == 200 and r.json()["state"] == "valid"
    Card.objects.filter(pk=card.pk).update(valid_until=timezone.localdate() - dt.timedelta(days=1))
    assert s.verify(card.token)["state"] == "expired"
    card_flow.run(card, "revoke", actor=w.manager, data={"reason": "Carte perdue"})
    assert s.verify(card.token)["state"] == "revoked"
    assert s.verify("nope")["state"] == "unknown"


def test_business_card_from_contacts(w):
    company = contact(w.a, "Brasseries du Cameroun", kind="company")
    person = contact(w.a, "Paul Mballa", kind="person")
    person.company, person.job_title, person.phone = company, "Directeur commercial", "+237 699 00 00 00"
    person.save()
    card = s.issue(template=CardTemplate.objects.get(entity=w.a, code="visite"), record_ref=person.pk,
                   actor=w.manager)
    assert card.organisation == "Brasseries du Cameroun" and "+237 699 00 00 00" in card.details
    assert card.valid_until is None
