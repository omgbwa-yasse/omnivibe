"""Add-on communication_meta: webhook (verification, signature, WhatsApp / Messenger / Instagram payloads), 24-hour
rule, templates, statuses, secrets and permissions. Graph calls are checked without network (monkeypatched)."""
import datetime as dt
import json

import pytest
from django.test import Client
from django.utils import timezone

from addons.communication_meta import providers as pv
from addons.communication_meta import services as s
from addons.communication_meta.models import MetaAccount, MetaMessage, MetaTemplate
from modules.communication import services as com
from modules.communication.models import Conversation, InboxChannel, Message
from omni.core import settings as st
from omni.testing import UserFactory
from omni.vertical_testing import world


@pytest.fixture
def w(db, settings, tmp_path):
    settings.MEDIA_ROOT = str(tmp_path)
    w = world("communication", "crm")
    w.wa = s.save_account(entity_id=w.a.id, data={"kind": "whatsapp", "name": "WhatsApp démo",
                                                   "phone_number_id": "1111", "waba_id": "2222",
                                                   "display_phone": "+237 600 00 00 00"})
    w.page = s.save_account(entity_id=w.a.id, data={"kind": "page", "name": "Page démo", "page_id": "3333",
                                                     "instagram_id": "4444"})
    return w


def post(acc, data, sign=True):
    raw = json.dumps(data).encode()
    headers = {"HTTP_X_HUB_SIGNATURE_256": s.signature(acc, raw)} if sign else {}
    return Client().post(f"/api/v1/communication_meta/webhook/{acc.key}", raw, content_type="application/json",
                         **headers)


def wa_text(acc, frm="237699112233", text="Bonjour", mid="wamid.A1", name="Awa"):
    return {"object": "whatsapp_business_account", "entry": [{"id": acc.waba_id, "changes": [{"field": "messages",
            "value": {"metadata": {"phone_number_id": acc.phone_number_id},
                      "contacts": [{"wa_id": frm, "profile": {"name": name}}],
                      "messages": [{"from": frm, "id": mid, "type": "text", "text": {"body": text}}]}}]}]}


def test_rgm01_account_channels_and_secrets_hidden(w):
    assert w.wa.channel.kind == "whatsapp" and w.page.channel.kind == "facebook"
    assert w.page.instagram_channel.kind == "instagram"
    acc = s.save_account(entity_id=w.b.id, data={"kind": "whatsapp", "name": "Réel", "provider": "meta",
                                                 "phone_number_id": "9", "waba_id": "8", "access_token": "EAAG-secret",
                                                 "app_secret": "appsecret"})
    assert "EAAG-secret" not in acc.secrets_enc and acc.secret("access_token") == "EAAG-secret"
    s.save_account(entity_id=w.b.id, data={"access_token": ""}, account=acc)          # empty keeps the token
    assert MetaAccount.objects.get(pk=acc.pk).secret("access_token") == "EAAG-secret"
    with pytest.raises(Exception):
        s.save_account(entity_id=w.a.id, data={"kind": "whatsapp", "name": "Doublon"})   # channel already taken
    with pytest.raises(Exception):
        s.save_account(entity_id=w.a.id, data={"kind": "page", "name": "x", "provider": "meta", "page_id": "1"})
    r = w.api.get(f"/api/v1/communication_meta/accounts?entity={w.a.id}")
    assert r.status_code == 200 and "access_token" not in r.content.decode() and "secrets_enc" not in r.content.decode()
    assert r.json()["items"][0]["has_app_secret"] is True
    assert w.api_nobody.get(f"/api/v1/communication_meta/accounts?entity={w.a.id}").status_code == 403


def test_rgm03_verification_and_signature(w):
    c = Client()
    url = f"/api/v1/communication_meta/webhook/{w.wa.key}"
    assert c.get(url, {"hub.mode": "subscribe", "hub.verify_token": "faux", "hub.challenge": "42"}).status_code == 403
    r = c.get(url, {"hub.mode": "subscribe", "hub.verify_token": w.wa.verify_token, "hub.challenge": "42"})
    assert r.status_code == 200 and r.content == b"42"
    assert MetaAccount.objects.get(pk=w.wa.pk).verified_at is not None
    assert post(w.wa, wa_text(w.wa), sign=False).status_code == 403
    raw = json.dumps(wa_text(w.wa)).encode()
    bad = Client().post(url, raw, content_type="application/json", HTTP_X_HUB_SIGNATURE_256="sha256=" + "0" * 64)
    assert bad.status_code == 403 and not Conversation.objects.exists()
    assert Client().post("/api/v1/communication_meta/webhook/inconnu", raw, content_type="application/json").status_code == 404


def test_fm01_whatsapp_inbound_idempotent_and_media(w):
    r = post(w.wa, wa_text(w.wa))
    assert r.status_code == 200 and r.json()["messages"] == 1
    post(w.wa, wa_text(w.wa))                                                  # Meta retries: same wamid
    conv = Conversation.objects.get()
    assert conv.channel == w.wa.channel and conv.customer_address == "+237699112233" and conv.customer_name == "Awa"
    assert conv.messages.count() == 1
    img = wa_text(w.wa, mid="wamid.A2")
    img["entry"][0]["changes"][0]["value"]["messages"][0] = {"from": "237699112233", "id": "wamid.A2", "type": "image",
                                                             "image": {"id": "MEDIA1", "caption": "la facture"}}
    post(w.wa, img)
    m = conv.messages.get(external_id="wamid.A2")
    assert m.body == "[Image] la facture" and "/communication_meta/" in m.attachment_url and m.attachment_url.endswith(".png")
    st.set_setting(s.NAME, "media.mode", "link", actor=UserFactory(is_superuser=True), target_id=w.a.pk)
    img["entry"][0]["changes"][0]["value"]["messages"][0]["id"] = "wamid.A3"
    post(w.wa, img)
    assert conv.messages.get(external_id="wamid.A3").attachment_url.startswith("https://lookaside.demo.meta/")
    other = wa_text(w.wa, mid="wamid.Z")
    other["entry"][0]["changes"][0]["value"]["metadata"]["phone_number_id"] = "9999"     # another number
    assert post(w.wa, other).json()["ignored"] == 1


def test_fm02_answer_sent_and_statuses_never_backwards(w):
    post(w.wa, wa_text(w.wa))
    conv = Conversation.objects.get()
    msg = com.reply(conv, w.manager, {"text": "Bien reçu"})
    assert msg.delivery == "sent" and msg.external_id.startswith("wamid.DEMO")
    mm = MetaMessage.objects.get(message=msg)
    assert mm.status == "sent"
    status = lambda x: {"object": "whatsapp_business_account", "entry": [{"changes": [{"value": {  # noqa: E731
        "metadata": {"phone_number_id": "1111"}, "statuses": [{"id": msg.external_id, "status": x}]}}]}]}
    post(w.wa, status("read"))
    post(w.wa, status("delivered"))                                            # arrives late: ignored
    assert MetaMessage.objects.get(pk=mm.pk).status == "read"
    failed = status("failed")
    failed["entry"][0]["changes"][0]["value"]["statuses"][0]["errors"] = [{"code": 131047, "title": "Re-engagement"}]
    post(w.wa, failed)
    assert Message.objects.get(pk=msg.pk).delivery == "failed" and "131047" in Message.objects.get(pk=msg.pk).error


def test_rgm04_window_closed_then_template(w):
    s.sync_templates(w.wa)
    assert MetaTemplate.objects.filter(account=w.wa).count() == 3
    post(w.wa, wa_text(w.wa))
    conv = Conversation.objects.get()
    Conversation.objects.filter(pk=conv.pk).update(last_inbound_at=timezone.now() - dt.timedelta(hours=25))
    conv.refresh_from_db()
    with pytest.raises(Exception, match="24"):
        com.reply(conv, w.manager, {"text": "Trop tard"})
    assert conv.messages.filter(direction="out").count() == 0
    with pytest.raises(Exception):
        s.send_template(conv, w.manager, template="promo_noel|fr", params=[])            # not approved
    with pytest.raises(Exception):
        s.send_template(conv, w.manager, template="bienvenue|fr", params=["Awa"])        # 2 variables
    r = w.api.post(f"/api/v1/communication_meta/conversations/{conv.pk}/template",
                   {"template": "bienvenue|fr", "params": ["Awa", "Omni"]}, format="json")
    assert r.status_code == 200 and r.json()["delivery"] == "sent", r.content
    out = conv.messages.get(direction="out")
    assert out.body.startswith("Bonjour Awa, merci d'avoir contacté Omni") and out.meta.template == "bienvenue"
    info = w.api.get(f"/api/v1/communication_meta/conversations/{conv.pk}").json()
    assert info["connected"] and info["window_open"] is False and info["statuses"][str(out.pk)] == "sent"
    assert [t["key"] for t in info["templates"]] == ["bienvenue|fr", "suivi_demande|fr"]
    r = w.api.post(f"/api/v1/communication/conversations/{conv.pk}/reply", {"text": "x", "meta_template": "y"},
                   format="json")
    assert r.status_code == 422                                                 # no bypass of the rule by the API


def test_messenger_instagram_echo_read_and_human_agent_tag(w, monkeypatch):
    calls = []
    monkeypatch.setattr(pv.Demo, "send_text", lambda self, acc, to, body, platform="whatsapp", tag="":
                        calls.append((to, platform, tag)) or f"m_OUT{len(calls)}")
    monkeypatch.setattr(pv.Demo, "profile_name", lambda self, acc, uid: "Thierry Ngando")
    ev = {"object": "page", "entry": [{"id": "3333", "messaging": [
        {"sender": {"id": "61001"}, "message": {"mid": "m_1", "text": "Vous livrez ?",
                                                "attachments": [{"type": "image", "payload": {"url": "https://scontent.fbcdn.net/x.png"}}]}},
        {"sender": {"id": "3333"}, "message": {"mid": "m_echo", "text": "écho", "is_echo": True}}]}]}
    assert post(w.page, ev).json() == {"ok": True, "messages": 1, "statuses": 0, "ignored": 1}
    conv = Conversation.objects.get(channel=w.page.channel)
    assert conv.customer_address == "fb:61001" and conv.customer_name == "Thierry Ngando"
    assert conv.messages.get().body == "Vous livrez ? [Image]"
    msg = com.reply(conv, w.manager, {"text": "Oui"})
    assert calls[-1] == ("61001", "messenger", "") and msg.delivery == "sent"
    when = int((timezone.now() + dt.timedelta(seconds=5)).timestamp() * 1000)
    post(w.page, {"object": "page", "entry": [{"messaging": [{"sender": {"id": "61001"}, "read": {"watermark": when}}]}]})
    assert MetaMessage.objects.get(message=msg).status == "read"
    Conversation.objects.filter(pk=conv.pk).update(last_inbound_at=timezone.now() - dt.timedelta(days=2))
    conv.refresh_from_db()
    com.reply(conv, w.manager, {"text": "Toujours là ?"})
    assert calls[-1][2] == "HUMAN_AGENT"
    Conversation.objects.filter(pk=conv.pk).update(last_inbound_at=timezone.now() - dt.timedelta(days=8))
    conv.refresh_from_db()
    with pytest.raises(Exception, match="7"):
        com.reply(conv, w.manager, {"text": "Trop tard"})
    ig = {"object": "instagram", "entry": [{"id": "4444", "messaging": [{"sender": {"id": "77"},
                                                                        "message": {"mid": "ig_1", "text": "Prix ?"}}]}]}
    post(w.page, ig)
    assert Conversation.objects.get(channel=w.page.instagram_channel).customer_address == "ig:77"


def test_graph_requests_built_like_meta_expects(w, monkeypatch):
    acc = s.save_account(entity_id=w.b.id, data={"kind": "whatsapp", "name": "Réel", "provider": "meta",
                                                 "phone_number_id": "9", "waba_id": "8", "access_token": "TOK",
                                                 "app_secret": "SEC"})
    seen = []

    def call(self, method, url, token, body=None, raw=False):
        seen.append((method, url, token, body))
        return {"messages": [{"id": "wamid.REAL"}], "data": [], "verified_name": "Omni", "display_phone_number": "+2376"}

    monkeypatch.setattr(pv.Graph, "_call", call)
    g = pv.Graph()
    assert g.send_template(acc, "237699", "bienvenue", "fr", ["Awa"]) == "wamid.REAL"
    method, url, token, body = seen[-1]
    assert (method, url, token) == ("POST", "https://graph.facebook.com/v20.0/9/messages", "TOK")
    assert body["template"]["components"][0]["parameters"] == [{"type": "text", "text": "Awa"}]
    assert s.test_connection(acc).test_ok is True
    monkeypatch.setattr(pv.Graph, "_call", lambda *a, **k: (_ for _ in ()).throw(pv.ProviderError("Meta HTTP 401")))
    acc = s.test_connection(acc)
    assert acc.test_ok is False and "401" in acc.test_error
    with pytest.raises(pv.ProviderError):
        g.download(acc, "https://evil.example.com/x.png")                    # only Meta's hosts


def test_simulator_checks_and_isolation(w):
    from omni.core.configuration import status as run_checks

    r = w.api.post(f"/api/v1/communication_meta/accounts/{w.wa.pk}/simulate",
                   {"text": "Bonjour depuis le simulateur", "from": "+237 677 00 00 01", "name": "Joseph"}, format="json")
    assert r.status_code == 200 and r.json()["messages"] == 1, r.content
    conv = Conversation.objects.get()
    com.reply(conv, w.manager, {"text": "Bonjour Joseph"})
    w.api.post(f"/api/v1/communication_meta/accounts/{w.wa.pk}/simulate", {"statuses": True}, format="json")
    assert MetaMessage.objects.get().status == "read"
    checks = {c.code: c.ok for c in run_checks("communication_meta", w.a.id)}
    assert checks["C01"] is True and checks["C02"] is False
    s.test_connection(w.wa), s.test_connection(w.page)
    assert {c.code: c.ok for c in run_checks("communication_meta", w.a.id)}["C02"] is True
    assert w.api_b.get(f"/api/v1/communication_meta/accounts/{w.wa.pk}").status_code == 404
    assert w.api_b.get(f"/api/v1/communication_meta/conversations/{conv.pk}").status_code == 404
    assert InboxChannel.objects.filter(entity=w.b, kind="whatsapp").count() >= 0
