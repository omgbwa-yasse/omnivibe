"""API of module 139: generic resources (/apps/ai_shell), the console routes and the MCP gateway."""

import json
from dataclasses import dataclass

from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.core.permissions import PermissionDenied, ensure_perm, has_perm
from omni.vertical import REGISTRY, VResource, _error

from . import (
    dashboard,  # noqa: F401  (indicators)
    i18n,  # noqa: F401  (French labels)
    mcp,
)
from . import services as s
from .models import AccessToken, CommandLog, ModulePolicy, PendingCommand

M = "ai_shell"
BASE = ["id", "entity_id"]
R = []


@dataclass(kw_only=True)
class ShellResource(VResource):
    own: bool = False                      # rows of the user only, unless `manage_tokens` / `view_all`

    def queryset(self, request):
        qs = super().queryset(request)
        if self.own and not has_perm(request.user, f"{M}.view_all"):
            qs = qs.filter(user=request.user)
        return qs


def res(model, slug, label, group, fields, writable=(), **kw):
    kw.setdefault("filters", set())
    R.append(ShellResource(model=model, endpoint=f"{M}/{slug}", module=M, label=label, group=group,
                           fields=[*BASE, *fields], writable=list(writable), **kw))


res(CommandLog, "journal", "Journal des commandes", "Console",
    ["user_id", "channel", "command", "verb", "target", "status", "message", "output_chars", "duration_ms",
     "token_id", "created_at"], [], own=True, ordering="-id",
    filters={"user_id", "channel", "verb", "status", "target"}, action_perms=("use_console", "view_all"))
res(PendingCommand, "pending", "Commandes à confirmer", "Console",
    ["user_id", "channel", "command", "preview", "result", "expires_at", "status", "decided_at"], [], own=True,
    ordering="-id", filters={"status", "channel"})
res(AccessToken, "tokens", "Jetons d'accès MCP", "Accès",
    ["user_id", "name", "scope", "modules", "prefix", "expires_at", "last_used_at", "revoked_at"],
    ["name", "modules", "expires_at"], own=True, before_save=s.token_rules, filters={"user_id", "scope"},
    actions={"revoke": s.revoke}, action_perms=("manage_tokens",))
res(ModulePolicy, "policies", "Politiques par module", "Accès", ["module", "access", "note"],
    ["module", "access", "note"], before_save=s.policy_rules, ordering="module", filters={"module", "access"})


def _ctx(request):
    from omni.api import _auth
    if denied := _auth(request):
        return denied, None, {}
    body = {}
    if request.method == "POST":
        try:
            body = json.loads(request.body or b"{}")
        except ValueError:
            return JsonResponse({"message": "invalid JSON"}, status=400), None, {}
    try:
        entity_id = int(request.GET.get("entity") or body.get("entity_id"))
    except (TypeError, ValueError):
        return JsonResponse({"message": "entity is required"}, status=400), None, {}
    return None, entity_id, body


@csrf_exempt
def run_view(request):
    """POST {entity_id, command} → {status, output, pending_id?}."""
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    denied, entity_id, body = _ctx(request)
    if denied:
        return denied
    return JsonResponse(s.run(user=request.user, entity_id=entity_id, line=str(body.get("command", ""))[:4000]))


@csrf_exempt
def decide_view(request, pk: int):
    """POST {entity_id, confirm: true|false} on a pending command."""
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    denied, entity_id, body = _ctx(request)
    if denied:
        return denied
    p = PendingCommand.objects.filter(pk=pk, entity_id=entity_id).first()
    if p is None:
        return JsonResponse({"message": "Not found"}, status=404)
    try:
        return JsonResponse(s.decide(user=request.user, pending=p, confirm=bool(body.get("confirm"))))
    except (PermissionDenied, ValidationError) as e:
        return _error(e)


@csrf_exempt
def token_view(request):
    """POST {entity_id, name, scope, modules, days} → the token, shown once."""
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    denied, entity_id, body = _ctx(request)
    if denied:
        return denied
    try:
        t, raw = s.issue_token(user=request.user, entity_id=entity_id, name=str(body.get("name", "")),
                               scope=str(body.get("scope", "read")), modules=str(body.get("modules", "")),
                               days=body.get("days"))
    except (PermissionDenied, ValidationError) as e:
        return _error(e)
    return JsonResponse({"id": t.pk, "token": raw, "prefix": t.prefix, "scope": t.scope,
                         "expires_at": t.expires_at.isoformat()}, status=201)


@csrf_exempt
def complete_view(request):
    """GET ?entity=&prefix= → completions for the console (verbs, modules, resources)."""
    denied, entity_id, _b = _ctx(request)
    if denied:
        return denied
    try:
        ensure_perm(request.user, f"{M}.use_console", entity_id=entity_id)
    except PermissionDenied as e:
        return _error(e)
    from . import engine
    out = sorted(engine.VERBS) + [r.endpoint for m in REGISTRY for r in REGISTRY[m]
                                  if m != M and s.policy(entity_id, m) != "none"
                                  and engine.can_view(request.user, r, entity_id)]
    return JsonResponse({"items": out})


urlpatterns = [
    path(f"{M}/run", run_view), path(f"{M}/pending/<int:pk>/decide", decide_view),
    path(f"{M}/new-token", token_view), path(f"{M}/complete", complete_view), path(f"{M}/mcp", mcp.mcp_view),
] + [u for r in R for u in r.urls()]
assert [r.endpoint for r in REGISTRY[M]] == [r.endpoint for r in R]

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("ai_shell", "pending", "journal")
