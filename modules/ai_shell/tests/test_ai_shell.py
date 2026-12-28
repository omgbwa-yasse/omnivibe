"""Module 139 AI console: grammar, discovery, rights, policies, preview/confirmation, budget, MCP, module 8."""
import json

import pytest

from modules.ai_shell import engine
from modules.ai_shell import services as s
from modules.ai_shell.models import AccessToken, CommandLog, ModulePolicy, PendingCommand
from modules.chat import services as chat
from modules.chat.models import Channel, Message
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting
from omni.testing import PositionFactory, UserFactory, holder
from omni.vertical import BusinessRuleError
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, client, module_perms, world

pytestmark = pytest.mark.django_db
M = "ai_shell"


@pytest.fixture
def w():
    w = world(M, "chat")
    shell = [p for p in module_perms(M) if p.endswith(("use_console", "view_ai_shell")) or "view_" in p]
    chat_basic = [p for p in module_perms("chat") if not p.endswith(("manage_channels", "moderate"))]
    w.alice = holder(PositionFactory(unit=w.unit, title="Alice"), f"{M}.use_console", *chat_basic)
    w.bob = holder(PositionFactory(unit=w.unit, title="Bob"), f"{M}.use_console",
                   *[p for p in chat_basic if p.startswith("chat.view")])
    w.nobody_shell = holder(PositionFactory(unit=w.unit, title="Sans console"), *chat_basic)
    w.general = Channel.objects.get(entity=w.a, name="general")
    chat.join(w.general, w.alice)
    for i in range(30):
        chat.post(user=w.alice, channel=w.general, body=f"Message numéro {i}")
    del shell
    return w


def run(w, user, line, **kw):
    return s.run(user=user, entity_id=w.a.pk, line=line, **kw)


def setp(w, key, value):
    set_setting(M, key, value, actor=UserFactory(is_superuser=True), target_id=w.a.pk)


def test_contract_defaults():
    assert_contract(M)


def test_defaults(w):
    assert_defaults_idempotent(M, w.a)
    assert ModulePolicy.objects.get(entity=w.a, module="hr").access == "read"


# ── Grammar ───────────────────────────────────────────────────────────────────────────────────
def test_parser():
    c = engine.parse('ls chat/messages channel_id=3 -n 5 -f id,body -s -id -q "bonjour à tous"')
    assert (c.verb, c.target, c.params, c.opts) == ("ls", "chat/messages", {"channel_id": "3"},
                                                    {"limit": "5", "fields": "id,body", "ordering": "-id",
                                                     "q": "bonjour à tous"})
    c = engine.parse('do chat/channels 4 archive-channel reason="Projet clos"')
    assert (c.pk, c.action, c.params) == (4, "archive_channel", {"reason": "Projet clos"})
    c = engine.parse('new chat/messages channel_id=1 body="Réunion à 9 h"')
    assert c.writes and c.params["body"] == "Réunion à 9 h"
    for bad in ("", "drop table", "get chat/messages", "do chat/channels 3", 'ls "x', "set chat/messages x"):
        with pytest.raises(engine.CommandError):
            engine.parse(bad)
    assert engine._coerce("true") is True and engine._coerce("12") == 12 and engine._coerce("[1,2]") == [1, 2]


# ── Discovery (RG03) ──────────────────────────────────────────────────────────────────────────
def test_help_is_progressive_and_short(w):
    top = run(w, w.alice, "help")["output"]
    names = [n.split("+")[0].rstrip("*") for n in top.splitlines()[1].split()]
    assert "chat" in names and "ai_shell" not in top and len(top) < 1500
    mod = run(w, w.alice, "help chat")["output"]
    assert "messages [rw]" in mod and "channels" in mod
    res = run(w, w.alice, "help chat/messages")["output"]
    assert "body:text+" in res and "filters:" in res and "channel_id" in res
    assert "transitions: archive_channel(active→archived)" in run(w, w.alice, "help chat/channels")["output"]
    assert "ls" in run(w, w.alice, "help verbs")["output"]


# ── Reading (RG01, RG08) ──────────────────────────────────────────────────────────────────────
def test_ls_get_count_hist_compact_output(w):
    out = run(w, w.alice, f"ls chat/messages channel_id={w.general.pk} -n 3 -f id,body -s -id")
    assert out["status"] == "ok"
    lines = out["output"].splitlines()
    assert lines[0].startswith("# 3 of 30") and "next: -o 3" in lines[0]
    assert lines[1] == "id\tbody" and "Message numéro 29" in lines[2]
    assert run(w, w.alice, f"count chat/messages channel_id={w.general.pk}")["output"] == "30"
    assert run(w, w.alice, 'count chat/messages -q "numéro 1"')["output"] == "11"
    m = Message.objects.filter(channel=w.general).first()
    got = run(w, w.alice, f"get chat/messages {m.pk} -f id,body,author_id")["output"]
    assert got.splitlines() == [f"ref: @chat/messages/{m.pk}", f"id: {m.pk}", "body: Message numéro 0",
                                f"author_id: {w.alice.pk}"]
    assert run(w, w.alice, f"hist chat/channels {w.general.pk}")["status"] == "ok"
    assert run(w, w.alice, "ls chat/messages bogus=1")["output"].startswith("error 400")
    assert "unknown field" in run(w, w.alice, "ls chat/messages -f nope")["output"]
    assert "unknown resource" in run(w, w.alice, "ls chat/nope")["output"]


def test_rights_are_the_users(w):
    priv = Channel.objects.create(entity=w.a, kind="private", name="secret")
    chat.ChannelMember.objects.create(entity=w.a, channel=priv, user=w.alice)
    chat.post(user=w.alice, channel=priv, body="confidentiel")
    assert run(w, w.bob, 'count chat/messages -q confidentiel')["output"] == "0"     # RG02 of module 15 applies
    assert run(w, w.alice, 'count chat/messages -q confidentiel')["output"] == "1"
    denied = run(w, w.nobody_shell, "help")
    assert denied["status"] == "error" and "permission" in denied["output"]
    assert run(w, w.outsider, "help")["status"] == "error"


def test_budget_cuts_long_output(w):
    setp(w, "output_chars", 500)
    out = run(w, w.alice, "ls chat/messages -n 100")["output"]
    assert len(out) < 600 and "output cut at 500" in out


def test_hidden_fields(w):
    setp(w, "hidden_fields", "body")
    m = Message.objects.filter(channel=w.general).first()
    assert "body: •••" in run(w, w.alice, f"get chat/messages {m.pk}")["output"]


# ── Writing: preview then confirmation (RG04) ─────────────────────────────────────────────────
def test_write_preview_then_confirm(w):
    n = Message.objects.count()
    res = run(w, w.alice, f'new chat/messages channel_id={w.general.pk} body="Réunion demain 9 h"')
    assert res["status"] == "preview" and "nothing saved" in res["output"] and Message.objects.count() == n
    assert "body: Réunion demain 9 h" in res["output"]
    p = PendingCommand.objects.get(pk=res["pending_id"])
    with pytest.raises(PermissionDenied):
        s.decide(user=w.bob, pending=p, confirm=True)
    done = s.decide(user=w.alice, pending=p, confirm=True)
    assert done["status"] == "ok" and done["output"].startswith("ok: chat/messages")
    assert Message.objects.filter(body="Réunion demain 9 h").count() == 1
    p.refresh_from_db()
    assert p.status == "done"
    with pytest.raises(BusinessRuleError):
        s.decide(user=w.alice, pending=p, confirm=True)


def test_preview_reports_business_rules(w):
    bad = run(w, w.bob, f'new chat/messages channel_id={w.general.pk} body="x"')
    assert bad["status"] == "error"                                  # no add permission / not a member
    empty = run(w, w.alice, f'new chat/messages channel_id={w.general.pk} body=" "')
    assert empty["status"] == "error" and "RG03" in empty["output"]
    assert "not writable" in run(w, w.alice, f"new chat/messages channel_id={w.general.pk} mentions=[1]")["output"]


def test_transitions_through_do(w):
    c = Channel.objects.create(entity=w.a, kind="public", name="projet", created_by=w.alice)
    assert chat.ChannelMember.objects.get(channel=c, user=w.alice).role == "admin"
    res = run(w, w.alice, f'do chat/channels {c.pk} archive_channel reason="Clos"')
    assert res["status"] == "preview"
    c.refresh_from_db()
    assert c.status == "active"
    s.decide(user=w.alice, pending=PendingCommand.objects.get(pk=res["pending_id"]), confirm=True)
    c.refresh_from_db()
    assert c.status == "archived"
    assert "unknown action" in run(w, w.alice, f"do chat/channels {c.pk} explode")["output"]


# ── Policies (RG02) and quota (RG06) ──────────────────────────────────────────────────────────
def test_policies(w):
    ModulePolicy.objects.create(entity=w.a, module="chat", access="read")
    assert "read only" in run(w, w.alice, f'new chat/messages channel_id={w.general.pk} body="x"')["output"]
    assert run(w, w.alice, "count chat/messages")["status"] == "ok"
    ModulePolicy.objects.filter(module="chat").update(access="none")
    assert "not allowed" in run(w, w.alice, "count chat/messages")["output"]
    assert "chat" not in run(w, w.alice, "help")["output"].splitlines()[1].split()


def test_quota_and_journal(w):
    setp(w, "daily_quota", 10)
    for _ in range(10):
        run(w, w.alice, "help")
    res = run(w, w.alice, "help")
    assert res["status"] == "error" and "RG06" in res["output"]
    log = CommandLog.objects.filter(user=w.alice).first()
    assert log.verb == "help" and log.channel == "console"


# ── Console API ───────────────────────────────────────────────────────────────────────────────
def test_console_api(w):
    api = client(w.alice)
    r = api.post("/api/v1/ai_shell/run", {"entity_id": w.a.pk, "command": "count chat/messages"}, format="json")
    assert r.json() == {"status": "ok", "output": "30"}
    r = api.post("/api/v1/ai_shell/run", {"entity_id": w.a.pk,
                                          "command": f'new chat/messages channel_id={w.general.pk} body="API"'},
                 format="json").json()
    d = api.post(f"/api/v1/ai_shell/pending/{r['pending_id']}/decide", {"entity_id": w.a.pk, "confirm": True},
                 format="json")
    assert d.json()["status"] == "ok"
    items = api.get("/api/v1/ai_shell/complete", {"entity": w.a.pk}).json()["items"]
    assert "ls" in items and "chat/messages" in items and not any(i.startswith("ai_shell/") for i in items)


# ── MCP gateway (RG07) ────────────────────────────────────────────────────────────────────────
def mcp(token, method, params=None, rid=1):
    from rest_framework.test import APIClient
    c = APIClient()
    return c.post("/api/v1/ai_shell/mcp", json.dumps({"jsonrpc": "2.0", "id": rid, "method": method,
                                                      "params": params or {}}),
                  content_type="application/json", HTTP_AUTHORIZATION=f"Bearer {token}")


def test_mcp_gateway(w):
    t, raw = s.issue_token(user=w.alice, entity_id=w.a.pk, name="Claude Desktop", scope="read")
    assert AccessToken.objects.get(pk=t.pk).token_hash != raw and raw.startswith("osh_")
    assert mcp("bad", "tools/list").status_code == 401
    init = mcp(raw, "initialize", {"protocolVersion": "2025-06-18"}).json()["result"]
    assert init["serverInfo"]["name"] == "omni"
    tools = [x["name"] for x in mcp(raw, "tools/list").json()["result"]["tools"]]
    assert tools == ["omni"]
    out = mcp(raw, "tools/call", {"name": "omni", "arguments": {"command": "count chat/messages"}}).json()["result"]
    assert out["content"][0]["text"] == "30" and out["isError"] is False
    wr = mcp(raw, "tools/call", {"name": "omni", "arguments": {"command": "new chat/messages body=x"}}).json()
    assert wr["result"]["isError"] and "omni_write" in wr["result"]["content"][0]["text"]
    t2, raw2 = s.issue_token(user=w.alice, entity_id=w.a.pk, name="Écriture", scope="write", modules="chat")
    assert [x["name"] for x in mcp(raw2, "tools/list").json()["result"]["tools"]] == ["omni", "omni_write"]
    res = mcp(raw2, "tools/call", {"name": "omni_write", "arguments": {
        "command": f'new chat/messages channel_id={w.general.pk} body="via MCP"'}}).json()["result"]
    assert not res["isError"] and Message.objects.filter(body="via MCP").exists()
    assert CommandLog.objects.filter(channel="mcp", token=t2).exists()
    s.revoke(t2, w.alice)
    assert mcp(raw2, "tools/list").status_code == 401


# ── Module 8 integration ──────────────────────────────────────────────────────────────────────
def test_assistant_receives_two_compact_tools(w):
    from omni import ai_tools
    names = [t.name for t in ai_tools.exposed(w.a.pk)]
    assert {"omni", "omni_write"} <= set(names) <= {"omni", "omni_write", "memory"}        # + memory with module 8
    spec = sum(len(t.description) for t in ai_tools.exposed(w.a.pk))
    assert spec < 1500
    out = ai_tools.get("omni").handler(user=w.alice, entity_id=w.a.pk, command="count chat/messages")
    assert out == {"output": "30"}
    refused = ai_tools.get("omni").handler(user=w.alice, entity_id=w.a.pk, command="new chat/messages body=x")
    assert "omni_write" in refused["output"]
    setp(w, "compact_assistant", False)
    assert len(ai_tools.exposed(w.a.pk)) > 2


def test_default_hidden_patterns_spare_ordinary_fields(w):
    hidden = s.hidden_matcher(w.a.pk)
    assert hidden("password_hash") and hidden("pin") and hidden("card_pin") and hidden("pin_code")
    assert not hidden("is_pinned") and not hidden("shipping") and not hidden("spinner")
