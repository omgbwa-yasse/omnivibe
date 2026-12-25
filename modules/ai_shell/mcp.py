"""MCP gateway of module 139 (Model Context Protocol, JSON-RPC 2.0 over HTTP POST).

Authorization: `Bearer osh_…` (personal token, RG07). Two tools: `omni` (read commands) and, with a write
token, `omni_write` (new / set / do / run of a write tool; the MCP client asks the person before each call)."""

import json

from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from . import services as s
from .ai_tools import DESCRIPTION, WRITE_DESCRIPTION, check_verb, lines_of

PROTOCOL = "2025-06-18"


def _tools(token) -> list[dict]:
    schema = {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}
    tools = [{"name": "omni", "description": DESCRIPTION, "inputSchema": schema,
              "annotations": {"readOnlyHint": True}}]
    if token.scope == "write":
        tools.append({"name": "omni_write", "description": WRITE_DESCRIPTION, "inputSchema": schema,
                      "annotations": {"readOnlyHint": False, "destructiveHint": False}})
    return tools


def _reply(rid, result=None, error=None):
    body = {"jsonrpc": "2.0", "id": rid}
    body["error" if error else "result"] = error or result
    return JsonResponse(body)


@csrf_exempt
def mcp_view(request):
    if request.method == "GET":
        return JsonResponse({"message": "MCP endpoint: POST JSON-RPC 2.0"}, status=405)
    auth = request.headers.get("Authorization", "")
    try:
        token = s.authenticate(auth.removeprefix("Bearer ").strip())
    except ValidationError:
        return JsonResponse({"jsonrpc": "2.0", "id": None,
                             "error": {"code": -32001, "message": "invalid token"}}, status=401)
    try:
        msg = json.loads(request.body or b"{}")
    except ValueError:
        return _reply(None, error={"code": -32700, "message": "parse error"})
    rid, method, params = msg.get("id"), msg.get("method", ""), msg.get("params") or {}
    if rid is None:                                       # notification (e.g. notifications/initialized)
        return JsonResponse({}, status=202)
    if method == "initialize":
        return _reply(rid, {"protocolVersion": params.get("protocolVersion") or PROTOCOL,
                            "capabilities": {"tools": {"listChanged": False}},
                            "serverInfo": {"name": "omni", "version": "0.1.0"},
                            "instructions": "Start with `help`, then `help <module>`; read before you write."})
    if method == "ping":
        return _reply(rid, {})
    if method == "tools/list":
        return _reply(rid, {"tools": _tools(token)})
    if method == "tools/call":
        name, args = params.get("name"), params.get("arguments") or {}
        line = str(args.get("command", ""))
        if name not in {t["name"] for t in _tools(token)}:
            return _reply(rid, error={"code": -32602, "message": f"unknown tool {name}"})
        lines = lines_of(line, token.entity_id) or [line]
        if problem := next((p for p in (check_verb(x, write=name == "omni_write") for x in lines) if p), ""):
            return _reply(rid, {"content": [{"type": "text", "text": problem}], "isError": True})
        results = [s.run(user=token.user, entity_id=token.entity_id, line=x, channel="mcp",
                         confirmed=name == "omni_write", token=token) for x in lines]
        text = results[0]["output"] if len(lines) == 1 else "\n\n".join(
            f"$ {x}\n{r['output']}" for x, r in zip(lines, results, strict=True))
        return _reply(rid, {"content": [{"type": "text", "text": text}],
                            "isError": all(r["status"] == "error" for r in results)})
    return _reply(rid, error={"code": -32601, "message": f"method not found: {method}"})
