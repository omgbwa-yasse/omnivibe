"""Module 73 Communication: one test per rule (RG01–RG18) and per acceptance criterion of docs/02."""
import datetime as dt

import pytest
from django.core import mail
from django.core.exceptions import ValidationError
from django.test import Client
from django.utils import timezone

from modules.communication import services as s
from modules.communication.models import (
    Announcement,
    BrandAsset,
    ChannelAgent,
    CommunicationPlan,
    Conversation,
    InboxChannel,
    MediaContact,
    Message,
    PlanAction,
    PressDistribution,
    PressRelease,
)
from modules.communication.workflows import announcement_flow, conversation_flow, press_flow
from modules.crm.models import Lead
from omni.core.models import Assignment
from omni.vertical import EVENTS, assign_number
from omni.testing import PositionFactory, UserFactory, contact, holder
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
    w = world("communication", "crm")
    w.agent1 = holder(PositionFactory(unit=w.unit, title="Agent 1"), *module_perms("communication"))
    w.agent2 = holder(PositionFactory(unit=w.unit, title="Agent 2"), *module_perms("communication"))
    w.mailbox = InboxChannel.objects.get(entity=w.a, code="email")
    w.wa = InboxChannel.objects.get(entity=w.a, code="whatsapp")
    for ch in (w.mailbox, w.wa):
        ChannelAgent.objects.create(entity=w.a, channel=ch, user=w.agent1)
        ChannelAgent.objects.create(entity=w.a, channel=ch, user=w.agent2)
    return w


def inbound(w, address="client@exemple.cm", body="Bonjour, je voudrais un devis", channel=None, **kw):
    return s.receive(channel=channel or w.mailbox, address=address, body=body, name=kw.pop("name", "Client"), **kw)


def test_contract_defaults_events(w):
    assert_contract("communication")
    assert_defaults_idempotent("communication", w.a)
    assert EVENTS["communication"] <= set(manifest("communication")["events"]["emits"])


def test_t10_isolation(w):
    assert_isolated(w.api_b, "communication/conversations", inbound(w).conversation_id)


def test_rg02_rg05_new_conversation_numbered_with_lead(w):
    msg = inbound(w, subject="Devis")
    conv = msg.conversation
    assert conv.number.startswith("CV-") and conv.lead is not None and conv.lead.email == "client@exemple.cm"
    assert conv.response_due_at is not None and conv.unread == 1


def test_rg03_known_contact_no_lead(w):
    c = contact(w.a, "Awa Ndiaye", kind="person")
    c.phone = "+237 699 11 22 33"
    c.refresh_search_keys()
    c.save()
    conv = inbound(w, address="237699112233", channel=w.wa).conversation
    assert conv.contact == c and conv.lead is None


def test_rg02_same_thread_and_idempotent_webhook(w):
    a = inbound(w, external_id="m1")
    again = inbound(w, external_id="m1")
    b = inbound(w, body="Relance")
    assert a.pk == again.pk and b.conversation_id == a.conversation_id
    assert Message.objects.filter(conversation_id=a.conversation_id).count() == 2


def test_rg04_least_busy_agent(w):
    first = inbound(w, address="a@x.cm").conversation
    second = inbound(w, address="b@y.cm").conversation
    assert {first.assignee, second.assignee} == {w.agent1, w.agent2}


def test_rg06_rg07_reply_email_and_pending(w):
    conv = inbound(w).conversation
    s.reply(conv, w.agent1, {"text": "Bonjour {{ name }}, voici notre offre."})
    conv.refresh_from_db()
    assert conv.status == "pending" and conv.first_response_at and conv.unread == 0
    assert len(mail.outbox) == 1 and "Bonjour Client" in mail.outbox[0].body
    inbound(w, body="Merci, et le délai ?")
    conv.refresh_from_db()
    assert conv.status == "open" and conv.response_due_at is not None


def test_rg08_canned_response(w):
    conv = inbound(w).conversation
    msg = s.reply(conv, w.agent1, {"canned": "/horaires"})
    assert "lundi au vendredi" in msg.body
    with pytest.raises(ValidationError):
        s.reply(conv, w.agent1, {"canned": "inconnu"})


def test_rg06_social_channel_manual_and_note(w):
    fb = InboxChannel.objects.get(entity=w.a, code="facebook")
    conv = inbound(w, address="fb:123456", channel=fb).conversation
    assert s.reply(conv, w.manager, {"text": "Bonjour"}).delivery == "manual"
    note = s.add_note(conv, w.manager, {"text": "Client important"})
    assert note.direction == "note" and len(mail.outbox) == 0


def test_rg09_resolve_reopen_and_close(w):
    conv = inbound(w).conversation
    with pytest.raises(ValidationError):
        conversation_flow.run(conv, "resolve", actor=w.manager, data={"satisfaction": 9})
    conv = conversation_flow.run(conv, "resolve", actor=w.manager, data={"satisfaction": 5})
    assert conv.status == "resolved" and conv.satisfaction == 5
    assert inbound(w, body="Encore une question").conversation_id == conv.pk      # reopens (P03)
    conv.refresh_from_db()
    assert conv.status == "open"


def test_rg10_rg11_sweep(w):
    conv = inbound(w).conversation
    Conversation.objects.filter(pk=conv.pk).update(response_due_at=timezone.now() - dt.timedelta(minutes=1))
    other = conversation_flow.run(inbound(w, address="z@z.cm").conversation, "resolve", actor=w.manager)
    Conversation.objects.filter(pk=other.pk).update(resolved_at=timezone.now() - dt.timedelta(days=20))
    out = s.sweep(w.a.id)
    assert out == {"overdue": 1, "closed": 1}


def test_public_inbound_webhook(w):
    c = Client()
    r = c.post(f"/api/v1/communication/inbound/{w.wa.token}", {"from": "+237677000111", "name": "Joseph",
                                                               "body": "Bonsoir", "external_id": "wamid.1"},
               content_type="application/json")
    assert r.status_code == 200 and r.json()["conversation"].startswith("CV-")
    assert c.post("/api/v1/communication/inbound/inconnu", {}, content_type="application/json").status_code == 404
    assert c.post(f"/api/v1/communication/inbound/{w.wa.token}", {"from": "", "body": ""},
                  content_type="application/json").status_code == 400


def test_api_inbox(w):
    conv = inbound(w).conversation
    Conversation.objects.filter(pk=conv.pk).update(assignee=w.manager)
    data = w.api.get(f"/api/v1/communication/inbox?entity={w.a.id}&box=mine&c={conv.pk}").json()
    assert data["conversations"][0]["id"] == conv.pk and data["thread"]["messages"][0]["direction"] == "in"
    r = w.api.post(f"/api/v1/communication/conversations/{conv.pk}/reply", {"text": "Bien reçu"}, format="json")
    assert r.status_code == 200, r.content
    assert w.api_nobody.get(f"/api/v1/communication/inbox?entity={w.a.id}").status_code == 403


def test_f06_to_lead(w):
    c = contact(w.a, "Connu", kind="person")
    c.email = "connu@x.cm"
    c.refresh_search_keys()
    c.save()
    conv = inbound(w, address="connu@x.cm").conversation
    assert conv.lead is None
    conv = s.to_lead(conv, w.manager, {})
    assert Lead.objects.filter(pk=conv.lead_id, email="connu@x.cm").exists()


# ── Press relations ───────────────────────────────────────────────────────────────────────────


def press(w, **kw):
    rel = PressRelease(entity=w.a, title="Lancement d'Omni", body="Texte du communiqué", author=w.manager,
                       created_by=w.manager, **kw)
    assign_number(rel, module="communication", setting="numbering.press_pattern", name="press")
    rel.save()
    return rel


def test_rg12_rg13_press_release(w):
    j = contact(w.a, "Journaliste", kind="person")
    j.email = "redaction@journal.cm"
    j.save()
    MediaContact.objects.create(entity=w.a, contact=j, outlet="Le Journal", lists="eco")
    rel = press(w, press_list="eco", embargo_until=timezone.now() + dt.timedelta(hours=2))
    assert rel.number.startswith("CP-")
    with pytest.raises(ValidationError):
        press_flow.run(rel, "publish", actor=w.manager)                  # not approved
    rel = press_flow.run(rel, "submit", actor=w.manager)
    with pytest.raises(ValidationError):
        press_flow.run(rel, "approve", actor=w.manager)                  # four eyes
    rel = press_flow.run(rel, "approve", actor=w.agent1)
    with pytest.raises(ValidationError):
        press_flow.run(rel, "publish", actor=w.manager)                  # embargo
    PressRelease.objects.filter(pk=rel.pk).update(embargo_until=timezone.now() - dt.timedelta(minutes=1))
    rel = press_flow.run(PressRelease.objects.get(pk=rel.pk), "publish", actor=w.manager)
    assert rel.status == "published" and rel.sent_count == 1 and len(mail.outbox) == 1
    assert PressDistribution.objects.filter(release=rel).exclude(sent_at=None).count() == 1


# ── Internal communication, brand, plan ───────────────────────────────────────────────────────


def test_rg14_rg16_announcement_and_reads(w):
    a = Announcement.objects.create(entity=w.a, title="Fermeture le 26/12", body="Les bureaux seront fermés.",
                                    requires_ack=True, created_by=w.manager)
    a = announcement_flow.run(a, "publish", actor=w.manager)
    assert a in s.visible_to(w.agent1, w.a.id)
    assert s.acknowledge(a, w.agent1, {})["acknowledged"] == 1
    stats = s.ack_rate(a)
    assert stats["target"] >= 3 and stats["acknowledged"] == 1
    other_unit = Announcement.objects.create(entity=w.a, title="Autre service", body="x", audience_units=[999999])
    other_unit = announcement_flow.run(other_unit, "publish", actor=w.manager)
    with pytest.raises(ValidationError):
        s.acknowledge(other_unit, w.agent1, {})
    feed = w.api.get(f"/api/v1/communication/feed?entity={w.a.id}").json()["items"]
    assert [i["title"] for i in feed] == ["Fermeture le 26/12"]


def test_rg17_brand_asset(w):
    bad = BrandAsset(entity=w.a, code="bleu", name="Bleu", kind="color", value="bleu")
    with pytest.raises(ValidationError):
        s.validate_asset(bad)
    s.validate_asset(BrandAsset(entity=w.a, code="bleu", name="Bleu", kind="color", value="#0B5FFF"))


def test_rg18_plan_actions(w):
    plan = CommunicationPlan.objects.create(entity=w.a, name="Plan 2027", year=2027)
    with pytest.raises(ValidationError):
        s.validate_action(PlanAction(entity=w.a, plan=plan, title="X", due_on=dt.date(2026, 5, 1)))
    PlanAction.objects.create(entity=w.a, plan=plan, title="Salon", due_on=dt.date(2027, 3, 1), state="done")
    PlanAction.objects.create(entity=w.a, plan=plan, title="Spot radio", due_on=dt.date(2027, 6, 1))
    assert s.plan_progress(plan, w.manager, {})["progress"] == 50.0
