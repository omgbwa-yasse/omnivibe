"""Module 8 — drivers (4 protocols), policy, masking, quotas, fallback, agent loop, confirmations, API."""
from __future__ import annotations

import datetime as dt
import json
import threading
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone
from rest_framework.test import APIClient

from modules.ai_assistant import permissions as P
from modules.ai_assistant import services as svc
from modules.ai_assistant.drivers import ChatResult, Driver, DriverError, get_driver, register
from modules.ai_assistant.models import AiModel, AiProvider, Conversation, ToolCall, UsageProfile, UsageRecord
from modules.tasks import permissions as TP
from modules.tasks.models import Task
from omni.core import settings as st
from omni.core.permissions import PermissionDenied
from omni.testing import EntityFactory, PositionFactory, UnitFactory, UserFactory, holder

# ---- a scripted driver for the agent loop --------------------------------------------------------

class Script:
    replies: list = []
    seen: list = []


@register
class FakeDriver(Driver):
    code = "fake"

    def chat(self, *, model, messages, tools=None, temperature=0.2, max_tokens=1024) -> ChatResult:
        Script.seen.append({"model": model, "messages": messages, "tools": tools})
        reply = Script.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply

    def list_models(self):
        return ["fake-small", "fake-large"]


@pytest.fixture
def org(db):
    Script.replies, Script.seen = [], []
    entity = EntityFactory(name="Mairie")
    unit = UnitFactory(entity=entity)
    admin = holder(PositionFactory(unit=unit), *P.ALL, TP.VIEW, TP.ADD)
    user = holder(PositionFactory(unit=unit), P.USE, TP.VIEW, TP.ADD)
    reader = holder(PositionFactory(unit=unit), P.USE)                    # no right on tasks
    provider = AiProvider.objects.create(entity=entity, name="Local", driver="fake", base_url="http://local",
                                         is_local=True, last_check_ok=True)
    model = AiModel.objects.create(provider=provider, model_id="fake-small", supports_tools=True,
                                   input_price=Decimal("1"), output_price=Decimal("2"))
    UsageProfile.objects.filter(entity=entity, code="chat").update(model=model)
    return type("Org", (), dict(entity=entity, admin=admin, user=user, reader=reader, provider=provider, model=model))


def chat(org, user=None):
    return svc.start_conversation(user=user or org.user, entity_id=org.entity.pk)


def test_defaults_installed_for_new_entities(org):
    assert set(UsageProfile.objects.filter(entity=org.entity).values_list("code", flat=True)) == {
        "chat", "summarize", "draft", "extract"}


def test_a03_text_answer_records_usage_and_system_prompt(org):
    Script.replies = [ChatResult(text="Bonjour !", input_tokens=1000, output_tokens=500)]
    conv = chat(org)
    answer = svc.send_message(user=org.user, conversation=conv, text="Salut")
    assert answer.content == "Bonjour !" and conv.title == "Salut"
    sent = Script.seen[0]["messages"]
    assert sent[0]["role"] == "system" and "Mairie" in sent[0]["content"] and sent[-1]["content"] == "Salut"
    record = UsageRecord.objects.get()
    assert record.cost == Decimal("0.002000") and record.input_tokens == 1000


def test_a04_read_tool_runs_with_the_users_rights(org):
    Task.objects.create(entity=org.entity, title="Rapport annuel", assignee=org.user)
    Script.replies = [ChatResult(tool_calls=[{"id": "c1", "name": "my_tasks", "arguments": {}}]),
                      ChatResult(text="Vous avez 1 tâche.")]
    conv = chat(org)
    answer = svc.send_message(user=org.user, conversation=conv, text="Mes tâches ?")
    assert answer.content == "Vous avez 1 tâche."
    call = ToolCall.objects.get(tool="my_tasks")
    assert call.status == "done" and call.result["tasks"][0]["title"] == "Rapport annuel"
    tool_msg = Script.seen[1]["messages"][-1]
    assert tool_msg["role"] == "tool" and tool_msg["tool_call_id"] == "c1"


def test_a05_write_tool_waits_for_confirmation(org):
    Script.replies = [ChatResult(tool_calls=[{"id": "c1", "name": "create_task",
                                              "arguments": {"title": "Appeler la préfecture"}}])]
    conv = chat(org)
    svc.send_message(user=org.user, conversation=conv, text="Crée une tâche")
    call = ToolCall.objects.get()
    assert call.status == "pending" and not Task.objects.exists()
    with pytest.raises(ValidationError):
        svc.send_message(user=org.user, conversation=conv, text="autre chose")      # decide first
    Script.replies = [ChatResult(text="Tâche créée.")]
    answer = svc.decide_tool(user=org.user, call=call, confirm=True)
    assert answer.content == "Tâche créée." and Task.objects.get().title == "Appeler la préfecture"
    with pytest.raises(ValidationError):
        svc.decide_tool(user=org.user, call=call, confirm=True)


def test_a06_refused_action_and_rights_of_the_module(org):
    Script.replies = [ChatResult(tool_calls=[{"id": "c1", "name": "create_task", "arguments": {"title": "x"}}]),
                      ChatResult(text="D'accord, rien n'est fait.")]
    conv = chat(org)
    svc.send_message(user=org.user, conversation=conv, text="Crée")
    svc.decide_tool(user=org.user, call=ToolCall.objects.get(), confirm=False)
    assert not Task.objects.exists() and ToolCall.objects.get().status == "refused"

    Script.replies = [ChatResult(tool_calls=[{"id": "c2", "name": "create_task", "arguments": {"title": "y"}}]),
                      ChatResult(text="Je n'ai pas pu.")]
    conv2 = chat(org, org.reader)
    svc.send_message(user=org.reader, conversation=conv2, text="Crée")
    svc.decide_tool(user=org.reader, call=conv2.tool_calls.get(), confirm=True)
    assert conv2.tool_calls.get().status == "failed" and not Task.objects.exists()   # RG01


def test_rg03_external_provider_needs_p01_and_rg04_masking(org):
    org.provider.is_local = False
    org.provider.save()
    conv = chat(org)
    with pytest.raises(svc.AiError):
        svc.send_message(user=org.user, conversation=conv, text="Bonjour")
    st.set_setting("ai_assistant", "policy.allow_external", True, actor=org.admin, target_id=org.entity.pk)
    Script.replies = [ChatResult(text="ok")]
    svc.send_message(user=org.user, conversation=conv, text="Écrire à jean@example.org ou au +237 699 11 22 33")
    sent = Script.seen[-1]["messages"][-1]["content"]
    assert "jean@example.org" not in sent and "[courriel]" in sent and "[téléphone]" in sent


def test_rg05_quotas(org):
    st.set_setting("ai_assistant", "quota.user_monthly_tokens", 100, actor=org.admin, target_id=org.entity.pk)
    UsageRecord.objects.create(entity=org.entity, user=org.user, profile_code="chat", input_tokens=80,
                               output_tokens=30)
    with pytest.raises(svc.AiError, match="quota"):
        svc.send_message(user=org.user, conversation=chat(org), text="x")
    st.set_setting("ai_assistant", "quota.user_monthly_tokens", 0, actor=org.admin, target_id=org.entity.pk)
    st.set_setting("ai_assistant", "quota.entity_monthly_cost", "1", actor=org.admin, target_id=org.entity.pk)
    UsageRecord.objects.create(entity=org.entity, profile_code="chat", cost=Decimal("1.5"))
    with pytest.raises(svc.AiError):
        svc.send_message(user=org.user, conversation=chat(org), text="x")


def test_rg06_fallback_model(org):
    backup = AiModel.objects.create(provider=org.provider, model_id="fake-large")
    UsageProfile.objects.filter(entity=org.entity, code="chat").update(fallback_model=backup)
    Script.replies = [DriverError("HTTP 503"), ChatResult(text="via le modèle de secours")]
    answer = svc.send_message(user=org.user, conversation=chat(org), text="x")
    assert answer.content == "via le modèle de secours" and answer.model == backup
    assert [r.ok for r in UsageRecord.objects.order_by("pk")] == [False, True]


def test_rg08_step_limit(org):
    st.set_setting("ai_assistant", "agent.max_steps", 2, actor=org.admin, target_id=org.entity.pk)
    loop = ChatResult(tool_calls=[{"id": "c", "name": "my_notifications", "arguments": {}}])
    Script.replies = [loop, loop]
    answer = svc.send_message(user=org.user, conversation=chat(org), text="x")
    assert "too many steps" in answer.content or "trop" in answer.content


def test_a07_run_profile_and_conversation_ownership(org):
    UsageProfile.objects.filter(entity=org.entity, code="summarize").update(model=org.model)
    Script.replies = [ChatResult(text="Résumé court.")]
    assert svc.run_profile(user=org.user, entity_id=org.entity.pk, profile_code="summarize", text="long") == \
        "Résumé court."
    assert Script.seen[-1]["tools"] is None
    conv = chat(org)
    with pytest.raises(PermissionDenied):
        svc.send_message(user=org.admin, conversation=conv, text="x")
    with pytest.raises(PermissionDenied):
        svc.start_conversation(user=UserFactory(), entity_id=org.entity.pk)


def test_admin_services_checks_and_report(org):
    from modules.ai_assistant.settings import chat_has_model, has_provider
    assert has_provider(org.entity.pk) and chat_has_model(org.entity.pk)
    p = svc.save_provider(actor=org.admin, entity_id=org.entity.pk, name="Claude", driver="anthropic",
                          base_url="https://api.anthropic.com", api_key="sk-secret")
    assert "sk-secret" not in p.secret_encrypted and p.last_check_ok is False
    with pytest.raises(PermissionDenied):
        svc.save_provider(actor=org.user, entity_id=org.entity.pk, name="x", driver="fake", base_url="http://x")
    with pytest.raises(ValidationError):
        svc.save_provider(actor=org.admin, entity_id=org.entity.pk, name="x", driver="nope", base_url="http://x")
    assert svc.test_provider(actor=org.admin, provider=org.provider) == ["fake-small", "fake-large"]
    m = svc.save_model(actor=org.admin, provider=org.provider, model_id="fake-large", supports_tools=True)
    svc.save_profile(actor=org.admin, entity_id=org.entity.pk, code="draft", model_id=m.pk)
    other = AiModel.objects.create(provider=AiProvider.objects.create(entity=EntityFactory(), name="o", driver="fake",
                                                                       base_url="http://o"), model_id="o")
    with pytest.raises(ValidationError):
        svc.save_profile(actor=org.admin, entity_id=org.entity.pk, code="draft", model_id=other.pk)
    Script.replies = [ChatResult(text="ok", input_tokens=10, output_tokens=5)]
    svc.send_message(user=org.user, conversation=chat(org), text="x")
    report = svc.usage_report(user=org.admin, entity_id=org.entity.pk, since=timezone.localdate())
    assert report["calls"] == 1 and report["by_model"][0]["input"] == 10
    with pytest.raises(PermissionDenied):
        svc.usage_report(user=org.user, entity_id=org.entity.pk, since=timezone.localdate())


def test_a09_purge(org):
    old = chat(org)
    Conversation.objects.filter(pk=old.pk).update(updated_at=timezone.now() - dt.timedelta(days=100))
    keep = chat(org)
    assert svc.purge_conversations() == 1
    assert list(Conversation.objects.values_list("pk", flat=True)) == [keep.pk]


# ---- real HTTP protocols against a local server --------------------------------------------------

class Fake(BaseHTTPRequestHandler):
    requests: list = []
    answer: dict = {}

    def do_POST(self):  # noqa: N802
        Fake.requests.append((self.path, {k.lower(): v for k, v in self.headers.items()},
                              json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
        body = json.dumps(Fake.answer).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


@pytest.fixture
def server():
    Fake.requests = []
    httpd = HTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_port}"
    httpd.shutdown()


TOOLS = [{"name": "search", "description": "d", "parameters": {"type": "object", "properties": {}}}]
MSGS = [{"role": "system", "content": "sys"}, {"role": "user", "content": "hi"}]


def test_openai_compatible_protocol(server):
    Fake.answer = {"choices": [{"message": {"content": None, "tool_calls": [
        {"id": "t1", "type": "function", "function": {"name": "search", "arguments": "{\"query\": \"x\"}"}}]}}],
        "usage": {"prompt_tokens": 7, "completion_tokens": 3}}
    r = get_driver("openai_compatible")(base_url=server + "/v1", api_key="k").chat(model="llama3", messages=MSGS,
                                                                                   tools=TOOLS)
    path, headers, body = Fake.requests[0]
    assert path == "/v1/chat/completions" and headers["authorization"] == "Bearer k"
    assert body["model"] == "llama3" and body["tools"][0]["type"] == "function"
    assert r.tool_calls == [{"id": "t1", "name": "search", "arguments": {"query": "x"}}] and r.input_tokens == 7


def test_anthropic_protocol(server):
    Fake.answer = {"content": [{"type": "text", "text": "Bonjour"}], "usage": {"input_tokens": 4, "output_tokens": 2}}
    msgs = MSGS + [{"role": "assistant", "content": "", "tool_calls": [{"id": "u1", "name": "search",
                                                                        "arguments": {}}]},
                   {"role": "tool", "tool_call_id": "u1", "name": "search", "content": "{}"}]
    r = get_driver("anthropic")(base_url=server, api_key="sk").chat(model="claude", messages=msgs, tools=TOOLS)
    path, headers, body = Fake.requests[0]
    assert path == "/v1/messages" and headers["x-api-key"] == "sk" and body["system"] == "sys"
    assert body["messages"][-1]["content"][0]["type"] == "tool_result" and body["tools"][0]["input_schema"]
    assert r.text == "Bonjour" and r.output_tokens == 2


def test_gemini_and_generic_protocols(server):
    Fake.answer = {"candidates": [{"content": {"parts": [{"text": "Salut"}]}}],
                   "usageMetadata": {"promptTokenCount": 3}}
    r = get_driver("gemini")(base_url=server, api_key="g").chat(model="gemini-pro", messages=MSGS)
    assert Fake.requests[0][0] == "/v1beta/models/gemini-pro:generateContent" and r.text == "Salut"
    Fake.answer = {"output": {"text": "généré"}}
    g = get_driver("http_generic")(base_url=server + "/gen", options={"response_path": "output.text"})
    assert g.chat(model="m", messages=MSGS).text == "généré"
    with pytest.raises(DriverError):
        get_driver("http_generic")(base_url=server, options={"response_path": "nope"}).chat(model="m", messages=MSGS)
    with pytest.raises(DriverError, match="connection"):
        get_driver("openai_compatible")(base_url="http://127.0.0.1:1", timeout=2).chat(model="m", messages=MSGS)


def test_api(org):
    c = APIClient()
    c.force_authenticate(org.user)
    e = org.entity.pk
    conv = c.post("/api/v1/ai/conversations", {"entity": e}, format="json").json()
    Script.replies = [ChatResult(tool_calls=[{"id": "c1", "name": "create_task", "arguments": {"title": "API"}}])]
    r = c.post(f"/api/v1/ai/conversations/{conv['id']}/messages", {"text": "Crée"}, format="json").json()
    assert r["pending"][0]["tool"] == "create_task"
    Script.replies = [ChatResult(text="Fait.")]
    r = c.post(f"/api/v1/ai/tool-calls/{r['pending'][0]['id']}/decide", {"confirm": True}, format="json").json()
    assert r["messages"][-1]["content"] == "Fait." and r["pending"] == []
    assert c.get(f"/api/v1/ai/conversations?entity={e}").json()[0]["title"] == "Crée"
    assert c.get(f"/api/v1/ai/providers?entity={e}").status_code == 403
    admin = APIClient()
    admin.force_authenticate(org.admin)
    data = admin.get(f"/api/v1/ai/providers?entity={e}").json()
    assert {"anthropic", "openai_compatible", "gemini", "http_generic"} <= {d["code"] for d in data["drivers"]}
    assert any(t["name"] == "create_task" and t["access"] == "write" for t in data["tools"])
    assert admin.post(f"/api/v1/ai/providers/{org.provider.pk}/test").json()["discovered"] == ["fake-small",
                                                                                              "fake-large"]
    org.provider.is_local = False
    org.provider.save()
    refused = c.post(f"/api/v1/ai/conversations/{conv['id']}/messages", {"text": "x"}, format="json")
    assert refused.status_code == 409 and refused.json()["code"] == "ai_refused"
    assert c.delete(f"/api/v1/ai/conversations/{conv['id']}").status_code == 204
