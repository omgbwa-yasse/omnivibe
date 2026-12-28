import json

import pytest
from django.test import Client

from addons.communication_webchat_widget.models import Widget
from modules.communication import services as com
from modules.communication.models import Conversation, InboxChannel
from omni.sector import RuleError
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db


def test_visitor_chats_agent_answers():
    w = world("communication", "crm")
    channel = InboxChannel.objects.get(entity=w.a, code="webchat")
    with pytest.raises(RuleError):
        Widget.objects.create(channel=InboxChannel.objects.get(entity=w.a, code="email"))
    wid = Widget.objects.create(channel=channel, allowed_origins=["www.exemple.cm"])
    c = Client()
    assert b"omni_chat_" in c.get(f"/api/v1/webchat/{wid.key}/widget.js").content
    assert c.post(f"/api/v1/webchat/{wid.key}/start", "{}", content_type="application/json",
                  HTTP_ORIGIN="https://evil.example.com").status_code == 403
    r = c.post(f"/api/v1/webchat/{wid.key}/start", json.dumps({"email": "awa@example.org", "page": "https://www.exemple.cm/prix"}),
               content_type="application/json", HTTP_ORIGIN="https://www.exemple.cm")
    assert r.status_code == 201 and r["Access-Control-Allow-Origin"] == "https://www.exemple.cm"
    sess = r.json()["session"]
    c.post(f"/api/v1/webchat/{wid.key}/messages", json.dumps({"session": sess, "body": "Bonjour, vos tarifs ?"}),
           content_type="application/json")
    conv = Conversation.objects.get(channel=channel)
    assert conv.customer_address == "awa@example.org"
    com.reply(conv, w.manager, {"text": "Bonjour Awa, voici nos tarifs."})
    msgs = c.get(f"/api/v1/webchat/{wid.key}/messages?session={sess}").json()["results"]
    assert [m["from"] for m in msgs] == ["me", "agent"]
    assert conv.messages.filter(direction="out").first().delivery == "sent"
