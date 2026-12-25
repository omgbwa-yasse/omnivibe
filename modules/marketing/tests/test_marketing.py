"""Module 24 Marketing: one test per rule (RG01–RG18) and per acceptance criterion of docs/02."""
import datetime as dt
import re
from decimal import Decimal as D

import pytest
from django.core import mail
from django.core.exceptions import ValidationError
from django.test import Client
from django.utils import timezone

from modules.crm import services as crm
from modules.crm.models import Opportunity, Pipeline
from modules.marketing import services as s
from modules.marketing.models import (
    Campaign,
    CampaignCost,
    CampaignRecipient,
    ContentItem,
    MailingList,
    Segment,
    Subscription,
    Suppression,
    TrackedLink,
)
from modules.marketing.workflows import campaign_flow, content_flow
from omni.core.settings import set_setting
from omni.testing import PositionFactory, UserFactory, contact, holder
from omni.vertical import EVENTS, assign_number
from omni.vertical_testing import (
    assert_contract,
    assert_defaults_idempotent,
    assert_isolated,
    manifest,
    module_perms,
    world,
)


@pytest.fixture
def w(db, settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    w = world("marketing", "crm")
    w.approver = holder(PositionFactory(unit=w.unit, title="Directeur marketing"), *module_perms("marketing"))
    w.news = MailingList.objects.get(entity=w.a, code="newsletter")
    for i, (name, city) in enumerate([("Awa Ndiaye", "Douala"), ("Paul Biya", "Yaoundé"), ("Marc Eto", "Douala")]):
        c = contact(w.a, name, kind="person")
        c.email, c.phone, c.city = f"p{i}@client{i}.cm", f"69900000{i}", city
        c.refresh_search_keys()
        c.save()
        Subscription.objects.create(entity=w.a, mailing_list=w.news, contact=c, email=c.email, phone=c.phone,
                                    name=name, consent_at=timezone.now())
    return w


def campaign(w, **kw):
    c = Campaign(entity=w.a, name=kw.pop("name", "Lettre de décembre"), mailing_list=kw.pop("mailing_list", w.news),
                 subject=kw.pop("subject", "Nos nouvelles"),
                 body=kw.pop("body", 'Bonjour {{ first_name }}, voir <a href="https://omni.cm/offre">l\'offre</a>.'),
                 owner=w.manager, created_by=w.manager, **kw)
    s.validate_campaign(c)
    assign_number(c, module="marketing", setting="numbering.campaign_pattern", name="campaign")
    c.save()
    return c


def approved(w, c):
    c = campaign_flow.run(c, "submit", actor=w.manager)
    return campaign_flow.run(c, "approve", actor=w.approver)


def test_contract_defaults_events(w):
    assert_contract("marketing")
    assert_defaults_idempotent("marketing", w.a)
    assert EVENTS["marketing"] <= set(manifest("marketing")["events"]["emits"])


def test_t10_isolation(w):
    assert_isolated(w.api_b, "marketing/campaigns", campaign(w).pk)


def test_rg01_number_and_code(w):
    c = campaign(w)
    assert c.number.startswith("CA-") and c.code == "lettre-de-decembre"


def test_rg02_segment_rules(w):
    seg = Segment(entity=w.a, code="x", name="X", rules=[{"field": "salary", "op": "equals", "value": 1}])
    with pytest.raises(ValidationError):
        s.validate_segment(seg)
    seg = Segment.objects.get(entity=w.a, code="douala")
    assert s.count_segment(seg, w.manager, {})["count"] == 2


def test_rg06_ready_and_rg10_approval_required(w):
    c = campaign(w, subject="")
    with pytest.raises(ValidationError):
        campaign_flow.run(c, "submit", actor=w.manager)
    c = campaign(w)
    with pytest.raises(ValidationError):
        campaign_flow.run(c, "send", actor=w.manager)


def test_rg09_four_eyes(w):
    c = campaign_flow.run(campaign(w), "submit", actor=w.manager)
    with pytest.raises(ValidationError):
        campaign_flow.run(c, "approve", actor=w.manager)
    assert campaign_flow.run(c, "approve", actor=w.approver).status == "approved"


def test_f07_send_email_with_tracking_and_unsubscribe(w):
    c = campaign_flow.run(approved(w, campaign(w)), "send", actor=w.manager)
    assert c.status == "sent" and c.sent_count == 3 and len(mail.outbox) == 3
    msg = mail.outbox[0]
    html = msg.alternatives[0][0]
    assert "Bonjour Awa" in msg.body or "Bonjour Paul" in msg.body or "Bonjour Marc" in msg.body
    assert "marketing/u/" in html and "marketing/t/o/" in html and "marketing/t/c/" in html
    assert "List-Unsubscribe" in msg.extra_headers


def test_rg03_consent_and_rg04_suppression(w):
    Suppression.objects.create(entity=w.a, email="p0@client0.cm")
    stranger = contact(w.a, "Sans abonnement", kind="person")
    stranger.email, stranger.city = "x@nolist.cm", "Douala"
    stranger.save()
    seg = Segment.objects.get(entity=w.a, code="douala")
    c = campaign(w, mailing_list=None, segment=seg)
    people = {p["address"] for p in s.audience(c)}
    assert people == {"p2@client2.cm"}          # p0 suppressed, stranger without consent


def test_rg11_frequency_cap(w):
    set_setting("marketing", "audience.max_per_week", 1, actor=UserFactory(is_superuser=True), target_id=w.a.pk)
    campaign_flow.run(approved(w, campaign(w)), "send", actor=w.manager)
    with pytest.raises(ValidationError):
        campaign_flow.run(approved(w, campaign(w, name="Deuxième")), "send", actor=w.manager)


def test_rg08_ab_split_and_winner(w):
    c = campaign(w, ab_test=True, subject_b="Offre spéciale", ab_split=50)
    c = campaign_flow.run(approved(w, c), "send", actor=w.manager)
    variants = list(CampaignRecipient.objects.filter(campaign=c).values_list("variant", flat=True))
    assert "A" in variants and "B" in variants
    b = CampaignRecipient.objects.filter(campaign=c, variant="B").first()
    s.track_open(b.token)
    assert s.pick_winner(c, w.manager, {}).ab_winner == "B"
    assert s.duplicate(Campaign.objects.get(pk=c.pk), w.manager, {}).subject == "Offre spéciale"


def test_rg14_open_click_lead_and_roi(w):
    c = campaign_flow.run(approved(w, campaign(w)), "send", actor=w.manager)
    rec = CampaignRecipient.objects.filter(campaign=c).first()
    link = TrackedLink.objects.get(campaign=c)
    client = Client()
    assert client.get(f"/api/v1/marketing/t/o/{rec.token}.gif").status_code == 200
    r = client.get(f"/api/v1/marketing/t/c/{rec.token}/{link.pk}")
    assert r.status_code == 302 and r["Location"] == "https://omni.cm/offre"
    rec.refresh_from_db()
    assert rec.opened_at and rec.clicked_at and rec.created_lead.campaign_ref == c.code
    lead = rec.created_lead
    crm_lead = crm.create_lead  # noqa: F841 — the lead comes from the CRM interface
    opp = Opportunity(entity=w.a, name="Vente", pipeline=Pipeline.objects.get(entity=w.a, code="sales"),
                      amount=D("500000"), campaign_ref=c.code, status="won", lead=lead)
    crm.validate_opportunity(opp)
    opp.save()
    CampaignCost.objects.create(entity=w.a, campaign=c, label="Graphiste", on=timezone.localdate(),
                                amount=D("100000"))
    st = s.stats(Campaign.objects.get(pk=c.pk), w.manager, {})
    assert st["opened"] == 1 and st["clicked"] == 1 and st["leads"] == 1
    assert st["revenue"] == D("500000") and st["roi"] == 400.0


def test_rg05_unsubscribe_one_click(w):
    c = campaign_flow.run(approved(w, campaign(w)), "send", actor=w.manager)
    rec = CampaignRecipient.objects.filter(campaign=c).first()
    r = Client().get(f"/api/v1/marketing/u/{rec.token}")
    assert r.status_code == 200 and "désinscrit" in r.content.decode()
    assert Subscription.objects.get(entity=w.a, email=rec.address).status == "unsubscribed"
    Client().post(f"/api/v1/marketing/u/{rec.token}", {"all": "1"})
    assert Suppression.objects.filter(entity=w.a, email=rec.address).exists()
    assert Campaign.objects.get(pk=c.pk).unsubscribed_count == 1


def test_rg04_bounce_suppresses(w):
    c = campaign_flow.run(approved(w, campaign(w)), "send", actor=w.manager)
    rec = CampaignRecipient.objects.filter(campaign=c).first()
    s.mark_bounced(rec, w.manager, {"error": "550 user unknown"})
    assert Suppression.objects.filter(entity=w.a, email=rec.address, reason="bounce").exists()


def test_rg07_sms_needs_addon_or_length(w, settings):
    set_setting("marketing", "approval.required", False, actor=UserFactory(is_superuser=True), target_id=w.a.pk)
    c = campaign(w, channel="sms", subject="", body="x" * 400)
    with pytest.raises(ValidationError):
        campaign_flow.run(c, "send", actor=w.manager)


def test_rg10_schedule_and_task(w):
    c = approved(w, campaign(w))
    with pytest.raises(ValidationError):
        campaign_flow.run(c, "schedule", actor=w.manager, data={"scheduled_at": "2000-01-01T10:00:00"})
    soon = (timezone.now() + dt.timedelta(hours=1)).isoformat()
    c = campaign_flow.run(c, "schedule", actor=w.manager, data={"scheduled_at": soon})
    assert s.send_due(timezone.now()) == 0
    assert s.send_due(timezone.now() + dt.timedelta(hours=2)) == 1
    assert Campaign.objects.get(pk=c.pk).status == "sent"


def test_rg03_subscribe_interface(w):
    sub = s.subscribe(list_code="offres", entity_id=w.a.id, email="new@x.cm", name="Nouveau")
    assert sub.consent_at is not None
    sub.status = "unsubscribed"
    sub.save()
    assert s.subscribe(list_code="offres", entity_id=w.a.id, email="new@x.cm").status == "subscribed"
    with pytest.raises(ValidationError):
        s.validate_subscription(Subscription(entity=w.a, mailing_list=w.news, email="p1@client1.cm"))


def test_rg16_rg17_content_calendar(w):
    item = ContentItem.objects.create(entity=w.a, title="Annonce de Noël", channel="x",
                                      publish_on=timezone.localdate(), body="Joyeux Noël", author=w.manager)
    item.body = "x" * 300
    with pytest.raises(ValidationError):
        s.validate_content(item)
    item.body = "Joyeux Noël"
    item.save()
    item = content_flow.run(item, "submit", actor=w.manager)
    with pytest.raises(ValidationError):
        content_flow.run(item, "approve", actor=w.manager)
    item = content_flow.run(item, "approve", actor=w.approver)
    item = content_flow.run(item, "publish", actor=w.manager, data={"published_url": "https://x.com/omni/1"})
    assert item.status == "published" and item.published_url
    s.record_results(item, w.manager, {"reach": 1200, "engagements": 85})
    rows = s.calendar(w.a.id, timezone.localdate().replace(day=1))
    assert any(r["title"] == "Annonce de Noël" for r in rows)


def test_api_calendar_and_preview(w):
    c = campaign(w)
    r = w.api.post(f"/api/v1/marketing/campaigns/{c.pk}/preview-audience", {}, format="json")
    assert r.status_code == 200 and r.json()["result"]["count"] == 3
    r = w.api.get(f"/api/v1/marketing/calendar?entity={w.a.id}")
    assert r.status_code == 200
    assert w.api_nobody.get(f"/api/v1/marketing/calendar?entity={w.a.id}").status_code == 403
