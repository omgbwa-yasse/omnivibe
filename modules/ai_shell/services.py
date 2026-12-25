"""Business rules of module 139 AI console (docs/02-fonctionnalites.md, RG01–RG10)."""

from __future__ import annotations

import datetime as dt
import fnmatch
import hashlib
import secrets
import time

from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.permissions import PermissionDenied, ensure_perm, has_perm
from omni.core.settings import get_setting
from omni.vertical import require

from . import engine as e
from .models import AccessToken, CommandLog, ModulePolicy, PendingCommand

M = "ai_shell"


def setting(key: str, entity_id: int):
    return get_setting(M, key, entity=entity_id)


# ── Policies (RG02) ───────────────────────────────────────────────────────────────────────────
def policy(entity_id: int, module: str, token: AccessToken | None = None) -> str:
    """none | read | write: the module policy, narrowed by the token (scope, modules)."""
    if module == M:
        return "none"                                   # the console never drives itself
    p = ModulePolicy.objects.filter(entity_id=entity_id, module=module, archived_at__isnull=True).first()
    mode = p.access if p else str(setting("default_access", entity_id))
    if token is not None:
        allowed = [m.strip() for m in token.modules.split(",") if m.strip()]
        if allowed and module not in allowed:
            return "none"
        if token.scope == "read" and mode == "write":
            mode = "read"
    return mode


def policy_rules(p: ModulePolicy, created: bool) -> None:
    from omni import ai_tools
    from omni.vertical import REGISTRY
    known = set(REGISTRY) | {t.module for t in ai_tools.all_tools()}
    require(p.module in known, "RG02", _("Unknown module."), "module")


# ── Sensitive fields (RG05) ───────────────────────────────────────────────────────────────────
def hidden_matcher(entity_id: int):
    patterns = [x.strip().lower() for x in str(setting("hidden_fields", entity_id)).split(",") if x.strip()]
    return lambda name: any(fnmatch.fnmatch(name.lower(), p) for p in patterns)


# ── Running a command ─────────────────────────────────────────────────────────────────────────
def _quota(user, entity_id: int) -> None:
    """RG06: at most P04 commands a day per person."""
    since = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
    limit = setting("daily_quota", entity_id)
    used = CommandLog.objects.filter(entity_id=entity_id, user=user, created_at__gte=since).count()
    require(used < limit, "RG06", _("Daily quota reached (%(n)s commands).") % {"n": limit})


def _budget(text: str, entity_id: int) -> str:
    """RG08: the output never exceeds P01 characters (the model reads it)."""
    limit = setting("output_chars", entity_id)
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit("\n", 1)[0]
    return cut + f"\n… output cut at {limit} characters: narrow with filters, -f or -n"


def run(*, user, entity_id: int, line: str, channel: str = "console", confirmed: bool = False,
        token: AccessToken | None = None) -> dict:
    """Parse, check, execute (or preview) one command; always journaled. Returns
    {"status": ok|preview|error, "output": str, "pending_id"?: int}."""
    started = time.monotonic()
    cmd = None
    result: dict
    try:
        ensure_perm(user, f"{M}.use_console", entity_id=entity_id)                    # RG01
        cmd = e.parse(line)
        _quota(user, entity_id)
        result = _execute(cmd, user, entity_id, line, channel, confirmed, token)
    except (e.CommandError, PermissionDenied, ValidationError) as exc:
        msg = exc.messages[0] if isinstance(exc, ValidationError) and hasattr(exc, "messages") else str(exc)
        if isinstance(exc, PermissionDenied):
            msg = f"permission denied ({exc})"
        result = {"status": "error", "output": f"error: {msg}"}
    result["output"] = _budget(result["output"], entity_id)
    CommandLog.objects.create(
        entity_id=entity_id, user=user, channel=channel, command=line[:4000], verb=cmd.verb if cmd else "",
        target=(cmd.target or cmd.action)[:120] if cmd else "", status=result["status"],
        message=result["output"][:500] if result["status"] == "error" else "", output_chars=len(result["output"]),
        duration_ms=int((time.monotonic() - started) * 1000), token=token, created_by=user)
    return result


def _execute(cmd: e.Command, user, entity_id: int, line: str, channel: str, confirmed: bool,
             token: AccessToken | None) -> dict:
    allowed = lambda module: policy(entity_id, module, token)                       # noqa: E731
    hidden = hidden_matcher(entity_id)
    if cmd.verb == "help":
        return {"status": "ok", "output": e.help_text(cmd, user, entity_id, allowed)}
    if cmd.verb == "find":
        return {"status": "ok", "output": _find(cmd, user, allowed)}
    if cmd.verb == "run":
        return _run_tool(cmd, user, entity_id, line, channel, confirmed, token, allowed)
    if cmd.verb == "call":
        return _call(cmd, user, entity_id, line, channel, confirmed, allowed, hidden)
    r = e.resource(cmd.target)
    mode = allowed(r.module)
    if mode == "none":
        raise e.CommandError(f"the AI is not allowed in module `{r.module}`")          # RG02
    if cmd.writes and mode != "write":
        raise e.CommandError(f"module `{r.module}` is read only for the AI")
    if cmd.writes:
        body = {k: e._coerce(v) for k, v in cmd.params.items()}
        accepted = _accepted(cmd, r)
        bad = [k for k in body if accepted is not None and k not in accepted]
        if bad:
            raise e.CommandError(f"not writable: {', '.join(bad)} — `help {e.name_of(r)}` shows the fields")
        if hidden_any := [k for k in body if hidden(k)]:
            raise e.CommandError(f"protected field(s): {', '.join(hidden_any)}")
        if not confirmed:
            return _preview(cmd, r, user, entity_id, line, channel, body, hidden)              # RG04
        return _write(cmd, r, user, entity_id, body, hidden)
    return _read(cmd, r, user, entity_id, hidden)


def _accepted(cmd: e.Command, r) -> list[str] | None:
    """Fields a write may send (RG10); None when the module checks them itself."""
    if e.is_kit(r):
        return None if cmd.verb == "do" else list(r.writable)
    if cmd.verb == "new":
        return list(r.writable) or None
    if cmd.verb == "set":
        return list(r.update_fields) or None
    action = r.actions.get(cmd.action)
    return list(action.params) or None if action else None


def _read(cmd: e.Command, r, user, entity_id: int, hidden) -> dict:
    if not e.can_view(user, r, entity_id):
        raise PermissionDenied(r.perm("view") or r.module)
    if cmd.verb == "hist" and not e.is_kit(r):
        if "history" not in r.actions:
            raise e.CommandError(f"{e.name_of(r)} has no history")
        status, data = e.call_view(r, user, entity_id, "GET", pk=cmd.pk, action="history")
        if status >= 400:
            return {"status": "error", "output": e.error_of(status, data)}
        return {"status": "ok", "output": render(data, hidden, limit=20)}
    if cmd.verb == "hist":
        status, data = e.call_view(r, user, entity_id, "GET", pk=cmd.pk, action="history")
        if status >= 400:
            return {"status": "error", "output": e.error_of(status, data)}
        rows = [{"at": x["at"][:16], "who": x["actor"], "action": x["action"],
                 "detail": x.get("data")} for x in data.get("data", [])[:20]]
        return {"status": "ok", "output": e.table(rows, ["at", "who", "action", "detail"], lambda _c: False)}
    if cmd.verb == "get":
        status, data = e.call_view(r, user, entity_id, "GET", pk=cmd.pk)
        if status >= 400:
            return {"status": "error", "output": e.error_of(status, data)}
        cols = [c for c in cmd.opts.get("fields", "").split(",") if c] or None
        return {"status": "ok", "output": f"ref: @{e.name_of(r)}/{cmd.pk}\n" + e.record(data, cols, hidden)}
    query = dict(cmd.params)
    if cmd.opts.get("q"):
        query["q"] = cmd.opts["q"]
    if cmd.opts.get("ordering"):
        query["ordering"] = cmd.opts["ordering"]
    if cmd.verb == "count":
        query["limit"] = 1
        status, data = e.call_view(r, user, entity_id, "GET", query=query)
        if status >= 400:
            return {"status": "error", "output": e.error_of(status, data)}
        return {"status": "ok", "output": str(data.get("total", len(data.get("data", []))))}
    limit = min(int(cmd.opts.get("limit") or setting("default_rows", entity_id)), setting("max_rows", entity_id))
    query["limit"], query["offset"] = limit, int(cmd.opts.get("offset") or 0)
    status, data = e.call_view(r, user, entity_id, "GET", query=query)
    if status >= 400:
        return {"status": "error", "output": e.error_of(status, data)}
    rows, total = data.get("data", []), data.get("total", 0)
    if not e.is_kit(r) and len(rows) > limit:                # a view that does not paginate
        rows = rows[query["offset"]:query["offset"] + limit]
    cols = [c for c in cmd.opts.get("fields", "").split(",") if c] or e.default_columns(r, rows)
    unknown = [c for c in cols if rows and c not in rows[0]]
    if unknown:
        raise e.CommandError(f"unknown field(s): {', '.join(unknown)} — `help {e.name_of(r)}`")
    head = f"# {len(rows)} of {total} (@{e.name_of(r)}/<id>)"
    if total > query["offset"] + len(rows):
        head += f" — next: -o {query['offset'] + len(rows)}"
    return {"status": "ok", "output": head + "\n" + e.table(rows, cols, hidden)}


def _write_call(cmd: e.Command, r, user, entity_id: int, body: dict, dry_run: bool):
    if cmd.verb == "new":
        return e.call_view(r, user, entity_id, "POST", body=body, dry_run=dry_run)
    if cmd.verb == "set":
        return e.call_view(r, user, entity_id, "PATCH", pk=cmd.pk, body=body, dry_run=dry_run)
    if cmd.action not in e.actions_of(r):
        raise e.CommandError(f"unknown action `{cmd.action}` — {r.endpoint} has: {', '.join(e.actions_of(r))}")
    return e.call_view(r, user, entity_id, "POST", pk=cmd.pk, action=cmd.action, body=body, dry_run=dry_run)


def _summary(cmd: e.Command, r, data: dict, hidden) -> str:
    if isinstance(data, dict) and "result" in data and len(data) == 1:
        res = data["result"]
        return e.cell(res, 1500) if not isinstance(res, dict) else e.record(res, None, hidden)
    # The person confirms what they read: the fields the command sets are always shown, long text included.
    cols = list(dict.fromkeys(c for c in [*e.default_columns(r, [data]), *cmd.params] if c in data)) or None
    return e.record(data, cols, hidden)


def _preview(cmd: e.Command, r, user, entity_id: int, line: str, channel: str, body: dict, hidden) -> dict:
    """RG04: dry run inside a rolled-back transaction (rules, numbering, transitions are really checked), then
    a pending command the user confirms within P03 minutes. An action with effects outside the database
    (mail, file, sync…) is not simulated: the preview only states it (module 140, P04)."""
    where = f"{cmd.verb} {e.name_of(r)}{f' {cmd.pk}' if cmd.pk else ''}{f' {cmd.action}' if cmd.action else ''}"
    if not e.is_kit(r) and not e.CATALOG.simulable(r.path_for(cmd.pk, cmd.action) if cmd.action else r.endpoint,
                                                   entity_id):
        preview = f"preview — not simulated (effects outside Omni's data) ({where}) with {body}"
    else:
        status, data = _write_call(cmd, r, user, entity_id, body, dry_run=True)
        if status >= 400:
            return {"status": "error", "output": e.error_of(status, data)}
        preview = f"preview — nothing saved yet ({where}):\n" + _summary(cmd, r, data, hidden)
    p = PendingCommand.objects.create(
        entity_id=entity_id, user=user, channel=channel, command=line, preview=preview,
        expires_at=timezone.now() + dt.timedelta(minutes=setting("pending_minutes", entity_id)), created_by=user)
    return {"status": "preview", "output": preview + f"\nconfirm with pending #{p.pk}", "pending_id": p.pk}


def _write(cmd: e.Command, r, user, entity_id: int, body: dict, hidden) -> dict:
    status, data = _write_call(cmd, r, user, entity_id, body, dry_run=False)
    if status >= 400:
        return {"status": "error", "output": e.error_of(status, data)}
    what = {"new": "created", "set": "updated", "do": f"{cmd.action} done"}[cmd.verb]
    ident = data.get("id", cmd.pk) if isinstance(data, dict) else cmd.pk
    ref = f"\nref: @{e.name_of(r)}/{ident}" if ident else ""
    return {"status": "ok", "output": f"ok: {e.name_of(r)} {ident} {what}{ref}\n" + _summary(cmd, r, data, hidden)}


def render(data: dict, hidden, limit: int = 20) -> str:
    """Any answer as text: a table for lists, `key: value` for an object."""
    if isinstance(data.get("data"), list):
        rows = [x for x in data["data"] if isinstance(x, dict)][:limit]
        if not rows:
            return f"# 0 of {data.get('total', 0)}"
        cols = [k for k in rows[0] if k != "entity_id" and not isinstance(rows[0][k], (dict, list))][:8]
        return f"# {len(rows)} of {data.get('total', len(rows))}\n" + e.table(rows, cols, hidden)
    if "result" in data and len(data) == 1 and not isinstance(data["result"], dict):
        return e.cell(data["result"], 1500)
    return e.record(data.get("result", data), None, hidden)


def _call(cmd: e.Command, user, entity_id: int, line: str, channel: str, confirmed: bool, allowed,
          hidden) -> dict:
    """`call METHOD path`: any route of a module, through its view (RG02 policy of the owning module)."""
    module = e.CATALOG.module_of_path(cmd.target)
    if not module:
        raise e.CommandError(f"no route `{cmd.target}` — `help <module>` lists the routes")
    mode = allowed(module)
    if mode == "none":
        raise e.CommandError(f"the AI is not allowed in module `{module}`")
    body = {k: e._coerce(v) for k, v in cmd.params.items()}
    if not cmd.writes:
        status, data = e.CATALOG.call_path(user, entity_id, "GET", cmd.target, query=cmd.params)
        if status >= 400:
            return {"status": "error", "output": e.error_of(status, data)}
        return {"status": "ok", "output": render(data, hidden, int(setting("default_rows", entity_id)))}
    if mode != "write":
        raise e.CommandError(f"module `{module}` is read only for the AI")
    if hidden_any := [k for k in body if hidden(k)]:
        raise e.CommandError(f"protected field(s): {', '.join(hidden_any)}")
    if not confirmed:
        if e.CATALOG.simulable(cmd.target, entity_id):
            status, data = e.CATALOG.call_path(user, entity_id, cmd.action, cmd.target, body=body, dry_run=True)
            if status >= 400:
                return {"status": "error", "output": e.error_of(status, data)}
            preview = f"preview — nothing saved yet ({cmd.action} {cmd.target}):\n" + render(data, hidden)
        else:
            preview = f"preview — not simulated (effects outside Omni's data) ({cmd.action} {cmd.target}) with {body}"
        p = PendingCommand.objects.create(
            entity_id=entity_id, user=user, channel=channel, command=line, preview=preview,
            expires_at=timezone.now() + dt.timedelta(minutes=setting("pending_minutes", entity_id)), created_by=user)
        return {"status": "preview", "output": preview + f"\nconfirm with pending #{p.pk}", "pending_id": p.pk}
    status, data = e.CATALOG.call_path(user, entity_id, cmd.action, cmd.target, body=body)
    if status >= 400:
        return {"status": "error", "output": e.error_of(status, data)}
    return {"status": "ok", "output": f"ok: {cmd.action} {cmd.target}\n" + render(data, hidden)}


def decide(*, user, pending: PendingCommand, confirm: bool) -> dict:
    """RG04: only its author confirms a pending command, once, before it expires; rights are checked again."""
    if pending.user_id != user.pk:
        raise PermissionDenied(f"{M}.confirm")
    require(pending.status == "pending", "RG04", _("This command is already decided."))
    if pending.expires_at < timezone.now():
        pending.status = "expired"
        pending.save(update_fields=["status"])
        raise ValidationError({"pending": [_("This command has expired; run it again.")]})
    pending.decided_at = timezone.now()
    if not confirm:
        pending.status = "refused"
        pending.save(update_fields=["status", "decided_at"])
        return {"status": "ok", "output": "refused: nothing changed"}
    res = run(user=user, entity_id=pending.entity_id, line=pending.command, channel=pending.channel, confirmed=True)
    pending.status = "done" if res["status"] == "ok" else "failed"
    pending.result = res["output"][:4000]
    pending.save(update_fields=["status", "decided_at", "result"])
    return res


# ── find and run ──────────────────────────────────────────────────────────────────────────────
def _find(cmd: e.Command, user, allowed) -> str:
    from omni.search import search
    groups = search(user=user, query=cmd.text, limit=5, only=cmd.target or None)
    lines = []
    for module, rows in groups.items():
        if allowed(module) == "none":
            continue
        for row in rows:
            lines.append("\t".join(e.cell(row.get(k)) for k in ("type", "id", "title", "subtitle", "url")
                                   if k in row) or e.cell(row))
            if module and not lines[-1].startswith(module):
                lines[-1] = f"{module}\t{lines[-1]}"
    return "\n".join(lines) or "no result"


def _run_tool(cmd: e.Command, user, entity_id: int, line: str, channel: str, confirmed: bool,
              token: AccessToken | None, allowed) -> dict:
    from omni import ai_tools
    tool = ai_tools.get(cmd.action)
    if tool is None or tool.name.startswith("omni"):
        raise e.CommandError(f"unknown tool `{cmd.action}` — `help run`")
    mode = allowed(tool.module)
    if mode == "none" or (tool.access != "read" and mode != "write"):
        raise e.CommandError(f"tool `{tool.name}` is not allowed to the AI here")
    args = {k: e._coerce(v) for k, v in cmd.params.items()}
    if tool.access != "read" and not confirmed:
        preview = f"preview — tool {tool.name} ({tool.access}) with {args}"
        p = PendingCommand.objects.create(
            entity_id=entity_id, user=user, channel=channel, command=line, preview=preview,
            expires_at=timezone.now() + dt.timedelta(minutes=setting("pending_minutes", entity_id)), created_by=user)
        return {"status": "preview", "output": preview + f"\nconfirm with pending #{p.pk}", "pending_id": p.pk}
    try:
        out = tool.handler(user=user, entity_id=entity_id, **args)
    except TypeError as exc:
        raise e.CommandError(f"bad parameters for {tool.name}: {exc}") from exc
    return {"status": "ok", "output": e.cell(out, 100000)}


# ── Access tokens of the MCP gateway (RG07) ───────────────────────────────────────────────────
def issue_token(*, user, entity_id: int, name: str, scope: str = "read", modules: str = "",
                days: int | None = None) -> tuple[AccessToken, str]:
    ensure_perm(user, f"{M}.use_console", entity_id=entity_id)
    require(bool(name.strip()), "RG07", _("Name the token."), "name")
    require(scope in ("read", "write"), "RG07", _("Unknown scope."), "scope")
    max_days = setting("token_days", entity_id)
    days = min(int(days or max_days), max_days)
    raw = "osh_" + secrets.token_urlsafe(32)
    t = AccessToken.objects.create(entity_id=entity_id, user=user, name=name.strip()[:100], scope=scope,
                                   modules=modules[:500], prefix=raw[:10],
                                   token_hash=hashlib.sha256(raw.encode()).hexdigest(),
                                   expires_at=timezone.now() + dt.timedelta(days=days), created_by=user)
    return t, raw


def token_rules(t: AccessToken, created: bool) -> None:
    require(not created, "RG07", _("Create a token with the « new token » action of the console."))
    actor = t.updated_by
    if t.user_id != actor.pk and not has_perm(actor, f"{M}.manage_tokens", entity_id=t.entity_id):
        raise PermissionDenied(f"{M}.manage_tokens")


def revoke(t: AccessToken, actor, data=None) -> AccessToken:
    if t.user_id != actor.pk and not has_perm(actor, f"{M}.manage_tokens", entity_id=t.entity_id):
        raise PermissionDenied(f"{M}.manage_tokens")
    t.revoked_at = timezone.now()
    t.save(update_fields=["revoked_at"])
    return t


def authenticate(raw: str) -> AccessToken:
    t = AccessToken.objects.filter(token_hash=hashlib.sha256(str(raw).encode()).hexdigest()).select_related(
        "user").first()
    require(t is not None and t.revoked_at is None and (t.expires_at is None or t.expires_at > timezone.now())
            and t.user.is_active, "RG07", _("Invalid, revoked or expired token."))
    AccessToken.objects.filter(pk=t.pk).update(last_used_at=timezone.now())
    return t


# ── Scheduled task ───────────────────────────────────────────────────────────────────────────
def daily(entity_id: int) -> dict:
    """Pending commands expire; the journal is purged after P07 days."""
    expired = PendingCommand.objects.filter(entity_id=entity_id, status="pending",
                                            expires_at__lt=timezone.now()).update(status="expired")
    limit = timezone.now() - dt.timedelta(days=setting("log_days", entity_id))
    purged = CommandLog.objects.filter(entity_id=entity_id, created_at__lt=limit).delete()[0]
    return {"expired": expired, "purged": purged}
