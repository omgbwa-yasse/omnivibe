"""Command language of module 139 (docs/02-fonctionnalites.md §2).

    help [module | module/resource]          ls <res> [k=v …] [-n N] [-o N] [-f a,b] [-s field] [-q text]
    get <res> <id> [-f a,b]                   count <res> [k=v …] [-q text]
    hist <res> <id>                           find "text" [module]
    new <res> k=v …                           set <res> <id> k=v …
    do <res> <id> <action> [k=v …]            run <tool> [k=v …]
    call <GET|POST|PATCH|DELETE> <path> [k=v …]   (routes listed by `help <module>`)

<res> is `module/resource` as in the API (`workflows/instances`). Every command goes through the resource views,
so entity isolation, permissions, business rules, numbering and life cycles are exactly those of the API.
Output is plain text (tab-separated tables), short on purpose: it is read by a language model."""

from __future__ import annotations

import json
import re
import shlex
from dataclasses import dataclass, field

from django.db import transaction
from django.test import RequestFactory

from omni.core.permissions import has_perm
from omni.vertical import REGISTRY, VResource

READ_VERBS = {"help", "ls", "get", "count", "hist", "find"}
WRITE_VERBS = {"new", "set", "do"}
VERBS = READ_VERBS | WRITE_VERBS | {"run", "call"}
HTTP = ("GET", "POST", "PUT", "PATCH", "DELETE")


class Catalog:
    """What module 139 reaches besides the vertical kit. Module 140 (ai_gateway) installs the real one: every
    route of every module. Without it, only the kit resources are reachable."""

    def resources(self) -> dict[str, list]:
        return {}

    def routes(self) -> dict[str, list]:
        return {}

    def visible(self, user, module: str, entity_id: int) -> bool:
        return False

    def module_of_path(self, path: str) -> str:
        return ""

    def call_path(self, user, entity_id: int, method: str, path: str, **kw) -> tuple[int, dict]:
        return 404, {"message": "no route"}

    def simulable(self, path: str, entity_id: int) -> bool:
        return True


CATALOG = Catalog()


def set_catalog(catalog: Catalog) -> None:
    global CATALOG
    CATALOG = catalog
SHORT_TYPES = {
    "CharField": "str", "SlugField": "str", "TextField": "text", "EmailField": "email", "URLField": "url",
    "IntegerField": "int", "PositiveIntegerField": "int", "PositiveSmallIntegerField": "int", "BigIntegerField": "int",
    "PositiveBigIntegerField": "int", "SmallIntegerField": "int", "DecimalField": "dec", "FloatField": "float",
    "BooleanField": "bool", "DateField": "date", "DateTimeField": "datetime", "TimeField": "time",
    "DurationField": "duration", "ForeignKey": "ref", "OneToOneField": "ref", "JSONField": "json",
    "FileField": "file", "ImageField": "file", "BinaryField": "binary", "BigAutoField": "int", "AutoField": "int",
    "UUIDField": "uuid",
}
TITLE_FIELDS = ("number", "code", "name", "title", "subject", "label", "reference", "full_name")


class CommandError(Exception):
    pass


@dataclass
class Command:
    verb: str
    target: str = ""
    pk: int | str | None = None
    action: str = ""
    params: dict[str, str] = field(default_factory=dict)
    opts: dict[str, str] = field(default_factory=dict)
    text: str = ""

    @property
    def module(self) -> str:
        return self.target.split("/", 1)[0] if self.target else ""

    @property
    def writes(self) -> bool:
        return self.verb in WRITE_VERBS or (self.verb == "call" and self.action != "GET")


_ID = re.compile(r"^(\d+|[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})$")


def _as_id(word: str) -> int | str | None:
    """A record id: a number or a UUID."""
    if not _ID.match(word):
        return None
    return int(word) if word.isdigit() else word.lower()


OPTS = {"-n": "limit", "-o": "offset", "-f": "fields", "-s": "ordering", "-q": "q"}


def parse(line: str) -> Command:
    """`verb target [id] [action] k=v … -n 5`; values with spaces go between quotes."""
    try:
        words = shlex.split(line.strip(), posix=True)
    except ValueError as e:
        raise CommandError(f"syntax: {e}") from e
    if not words:
        raise CommandError("empty command — type `help`")
    verb = words.pop(0).lower()
    if verb not in VERBS:
        raise CommandError(f"unknown verb `{verb}` — verbs: {', '.join(sorted(VERBS))}")
    cmd = Command(verb=verb)
    positional: list[str] = []
    i = 0
    while i < len(words):
        w = words[i]
        if w in OPTS:
            if i + 1 >= len(words):
                raise CommandError(f"{w} needs a value")
            cmd.opts[OPTS[w]] = words[i + 1]
            i += 2
            continue
        m = re.match(r"^([A-Za-z_][\w.]*)=(.*)$", w, re.S)
        if m:
            cmd.params[m.group(1)] = m.group(2)
        else:
            positional.append(w)
        i += 1
    if verb == "find":
        if not positional:
            raise CommandError('usage: find "text" [module]')
        cmd.text = positional[0]
        cmd.target = positional[1] if len(positional) > 1 else ""
        return cmd
    if verb == "run":
        if not positional:
            raise CommandError("usage: run <tool> [k=v …] — `help run` lists the tools")
        cmd.action = positional[0]
        return cmd
    if verb == "help":
        cmd.target = positional[0] if positional else ""
        return cmd
    if verb == "call":
        if len(positional) != 2 or positional[0].upper() not in HTTP:
            raise CommandError("usage: call <GET|POST|PATCH|DELETE> <path> [k=v …]")
        cmd.action, cmd.target = positional[0].upper(), positional[1].strip("/")
        return cmd
    if not positional:
        raise CommandError(f"usage: {verb} <module/resource> …")
    cmd.target = positional.pop(0).strip("/")
    if verb in ("get", "set", "do", "hist"):
        if not positional or _as_id(positional[0]) is None:
            raise CommandError(f"usage: {verb} {cmd.target} <id> …")
        cmd.pk = _as_id(positional.pop(0))
    if verb == "do":
        if not positional:
            raise CommandError(f"usage: do {cmd.target} {cmd.pk} <action> [k=v …] — `help {cmd.target}`")
        cmd.action = positional.pop(0).replace("-", "_")
    if positional:
        raise CommandError(f"unexpected word `{positional[0]}` — write filters and values as key=value")
    return cmd


# ── Resources and help ────────────────────────────────────────────────────────────────────────
def name_of(r) -> str:
    """`module/resource`, the address of a resource in commands and links."""
    if isinstance(r, VResource):
        return r.endpoint
    return getattr(r, "name", "") or r.endpoint


def short(r) -> str:
    return name_of(r).split("/", 1)[1]


def modules() -> list[str]:
    return sorted(set(REGISTRY) | set(CATALOG.resources()) | set(CATALOG.routes()))


def resources_of(module: str) -> list:
    return list(REGISTRY.get(module, [])) + list(CATALOG.resources().get(module, []))


def resource(target: str):
    module = target.split("/", 1)[0]
    found = resources_of(module)
    for r in found:
        if name_of(r) == target:
            return r
    if module not in modules():
        raise CommandError(f"unknown module `{module}` — `help` lists yours")
    names = ", ".join(short(r) for r in found)
    hint = f" — {module} has: {names}" if names else f" — `help {module}` lists its routes (use call)"
    raise CommandError(f"unknown resource `{target}`{hint}")


def is_kit(r) -> bool:
    return isinstance(r, VResource)


def can_view(user, r, entity_id: int) -> bool:
    if is_kit(r):
        return has_perm(user, r.perm("view"), entity_id=entity_id)
    return CATALOG.visible(user, r.module, entity_id)


def can_write(user, r, entity_id: int) -> bool:
    if is_kit(r):
        return bool(r.writable) and has_perm(user, r.perm("add"), entity_id=entity_id)
    return bool(r.can_create or r.update_fields or r.actions)


def module_visible(user, module: str, entity_id: int) -> bool:
    if module in REGISTRY:
        return any(can_view(user, r, entity_id) for r in REGISTRY[module])
    return CATALOG.visible(user, module, entity_id)


def _field_meta(r, name: str) -> dict:
    if getattr(r, "model", None) is None:
        return {"type": "any", "required": False, "choices": None, "editable": True}
    try:
        f = r.model._meta.get_field(name.removesuffix("_id"))
    except Exception:                                        # noqa: BLE001 — computed column
        return {"type": "computed", "required": False, "choices": None, "editable": False}
    kind = SHORT_TYPES.get(f.get_internal_type(), f.get_internal_type())
    if f.is_relation and f.related_model:
        kind = f"ref({f.related_model._meta.model_name})"
    return {"type": kind, "required": not (f.blank or f.null or f.has_default()),
            "choices": [str(v) for v, _l in f.choices] if getattr(f, "choices", None) else None}


def actions_of(r) -> list[str]:
    if not is_kit(r):
        return list(r.actions)
    out = list(r.workflow.transitions) if r.workflow else []
    out += [a for a in (r.actions or {}) if a not in out]
    if hasattr(r.model, "archived_at"):
        out += ["archive", "restore"]
    return out


def _parents() -> dict[str, str]:
    """Add-on → its module, from the manifests (kind addon, parent)."""
    from django.apps import apps
    out = {}
    for cfg in apps.get_app_configs():
        m = getattr(cfg, "manifest", None)
        if m is not None and getattr(m, "parent", None):
            out[m.name] = m.parent
    return out


def parent_of(module: str, names: list[str] | None = None) -> str:
    return _parents().get(module, "")


def addons_of(module: str, names: list[str]) -> list[str]:
    return [n for n in names if parent_of(n) == module]


def help_text(cmd: Command, user, entity_id: int, allowed) -> str:
    """Progressive discovery: modules → resources → fields; only what the user and the policy allow."""
    if not cmd.target:
        names = []
        for module in modules():
            mode = allowed(module)
            if mode == "none" or not module_visible(user, module, entity_id):
                continue
            if any(can_view(user, r, entity_id) for r in resources_of(module)) or CATALOG.routes().get(module):
                names.append((module, "" if mode == "write" else "(r)"))
        marks = dict(names)
        groups: dict[str, int] = {}
        for m, _mark in names:
            if p := parent_of(m):
                groups[p] = groups.get(p, 0) + 1
        shown = [m for m, _ in names if not parent_of(m)] + [p for p in groups if p not in marks]
        lines = ["# your modules — (r) read only; +n: its add-ons (`help <module>`); * module itself not open to you",
                 " ".join(f"{m}{marks.get(m, '*')}" + (f"+{groups[m]}" if m in groups else "") for m in sorted(shown)),
                 "# verbs: ls get count hist find new set do call run help — `help verbs` for the grammar"]
        return "\n".join(lines)
    if cmd.target == "verbs":
        return (__doc__ or "").split("\n\n")[1].strip()
    if cmd.target == "run":
        from omni import ai_tools
        rows = [f"{t.name} [{t.access}] {t.description} params: "
                f"{','.join(t.parameters.get('properties', {}))}" for t in ai_tools.all_tools()
                if allowed(t.module) != "none" and not t.name.startswith("omni")]
        return "# tools (run <tool> k=v …)\n" + "\n".join(rows)
    if "/" not in cmd.target:
        has_addons = any(parent_of(m) == cmd.target for m in modules())
        if (cmd.target not in modules() and not has_addons) or allowed(cmd.target) == "none" \
                or (not module_visible(user, cmd.target, entity_id) and not has_addons):
            raise CommandError(f"unknown or forbidden module `{cmd.target}`")
        lines = [f"# {cmd.target} (help {cmd.target}/<resource> for fields)"]
        for r in resources_of(cmd.target):
            if not can_view(user, r, entity_id):
                continue
            w = "rw" if can_write(user, r, entity_id) else "r"
            acts = actions_of(r)
            lines.append(f"{short(r)} [{w}] {r.label}" + (f" — do: {','.join(acts)}" if acts else ""))
        visible = [m for m in modules() if allowed(m) != "none" and module_visible(user, m, entity_id)]
        subs = addons_of(cmd.target, visible)
        if subs:
            lines.append(f"# add-ons (help <add-on>): {' '.join(subs)}")
        routes = CATALOG.routes().get(cmd.target, [])
        if routes:
            lines.append("# routes (call METHOD path; <x> is an id)")
            lines += [f"{'|'.join(m.upper() for m in x.methods)} {x.path}" + (f" — {x.doc}" if x.doc else "")
                      for x in routes[:40]]
        return "\n".join(lines)
    r = resource(cmd.target)
    if not can_view(user, r, entity_id) or allowed(r.module) == "none":
        raise CommandError(f"`{cmd.target}`: permission denied")
    if not is_kit(r):
        return _help_gateway(r)
    parts = []
    for name in r.fields:
        meta = _field_meta(r, name)
        mark = ("+" if name in r.writable else "") + ("*" if meta["required"] and name in r.writable else "")
        kind = meta["type"] + (f"({'|'.join(meta['choices'][:12])})" if meta["choices"] else "")
        parts.append(f"{name}:{kind}{mark}")
    lines = [f"# {r.endpoint} — {r.label} (+ writable, * required)", "fields: " + " ".join(parts)]
    if r.filters:
        lines.append("filters: " + " ".join(sorted(r.filters)) + " (also __in, __gte, __lte, __isnull)")
    lines.append(f"order: {r.ordering} — sortable with -s")
    if r.workflow:
        lines.append("transitions: " + " ".join(f"{k}({'|'.join(t.sources)}→{t.target})"
                                                for k, t in r.workflow.transitions.items()))
    extra = [a for a in actions_of(r) if not (r.workflow and a in r.workflow.transitions)]
    if extra:
        lines.append("actions: " + " ".join(extra))
    return "\n".join(lines)


def _help_gateway(r) -> str:
    lines = [f"# {name_of(r)} — {r.label}"]
    if r.fields:
        lines.append("fields: " + " ".join(r.fields))
    if r.can_create:
        lines.append("new: " + (" ".join(r.writable) or "(fields checked by the module)"))
    if r.update_fields and r.detail_path:
        lines.append("set: " + " ".join(r.update_fields))
    if r.filters:
        lines.append("filters: " + " ".join(sorted(r.filters)))
    elif r.filters is None:
        lines.append("filters: query parameters of the module (an unknown one is refused)")
    if r.actions:
        lines.append("do: " + " ".join(f"{k}{'' if a.detail else '*'}({','.join(a.params)})"
                                      for k, a in r.actions.items()) + "  (* without id: do <res> 0 <action>)")
    return "\n".join(lines)


# ── Execution through the resource views ─────────────────────────────────────────────────────
def _coerce(v: str):
    low = v.lower()
    if low in ("true", "false"):
        return low == "true"
    if low in ("null", "none"):
        return None
    if re.fullmatch(r"-?\d+", v):
        return int(v)
    if v[:1] in "[{":
        try:
            return json.loads(v)
        except ValueError:
            return v
    return v


def call_view(r: VResource, user, entity_id: int, method: str, pk: int | None = None, action: str = "",
              query: dict | None = None, body: dict | None = None, dry_run: bool = False) -> tuple[int, dict]:
    if not is_kit(r):
        return r.call(user, entity_id, method, pk=pk or None, action=action, query=query, body=body,
                      dry_run=dry_run)
    rf = RequestFactory()
    path = f"/api/v1/{r.endpoint}" + (f"/{pk}" if pk else "") + (f"/{action}" if action else "")
    q = {"entity": str(entity_id), **{k: str(v) for k, v in (query or {}).items()}}
    if method == "GET":
        request = rf.get(path, q)
    else:
        payload = json.dumps({**({"entity_id": entity_id} if method == "POST" and not pk else {}), **(body or {})},
                             default=str)
        request = rf.generic(method, path, payload, content_type="application/json", HTTP_X_OMNI_ENTITY=str(entity_id))
    request.user = user
    with transaction.atomic():
        if action and action != "history":
            response = r.action_view(request, pk, action)
        elif action == "history":
            response = r.history_view(request, pk)
        elif pk:
            response = r.detail_view(request, pk)
        else:
            response = r.list_view(request)
        if dry_run:
            transaction.set_rollback(True)
    try:
        data = json.loads(response.content or b"{}")
    except ValueError:
        data = {"message": response.content[:300].decode(errors="replace")}
    return response.status_code, data


def error_of(status: int, data: dict) -> str:
    msg = data.get("message") or ""
    errors = data.get("errors") or {}
    if isinstance(errors, dict) and errors:
        msg += " " + "; ".join(f"{k}: {' '.join(map(str, v if isinstance(v, list) else [v]))}"
                               for k, v in errors.items())
    if not msg and isinstance(data, dict):
        msg = "; ".join(f"{k}: {' '.join(map(str, v if isinstance(v, list) else [v]))}" for k, v in data.items())
    return f"error {status}: {msg.strip() or 'refused'}"


# ── Formatting ────────────────────────────────────────────────────────────────────────────────
def cell(v, width: int = 60) -> str:
    if v is None:
        return ""
    if isinstance(v, (dict, list)):
        v = json.dumps(v, ensure_ascii=False, default=str)
    s = str(v).replace("\t", " ").replace("\r", " ").replace("\n", " ⏎ ")
    return s if len(s) <= width else s[: width - 1] + "…"


def default_columns(r, rows: list[dict] | None = None) -> list[str]:
    if not r.fields and rows:
        return [k for k in rows[0] if k != "entity_id" and not isinstance(rows[0][k], (dict, list))][:7]
    cols = ["id"]
    for name in TITLE_FIELDS:
        if name in r.fields:
            cols.append(name)
    for name in r.fields:
        if len(cols) >= 7:
            break
        if name in cols or name in ("entity_id",):
            continue
        meta = _field_meta(r, name)
        if meta["type"] in ("text", "json", "binary", "file", "computed"):
            continue
        cols.append(name)
    if "status" in r.fields and "status" not in cols:
        cols.append("status")
    return cols


def table(rows: list[dict], cols: list[str], hidden) -> str:
    out = ["\t".join(cols)]
    for row in rows:
        out.append("\t".join("•••" if hidden(c) else cell(row.get(c)) for c in cols))
    return "\n".join(out)


def record(row: dict, cols: list[str] | None, hidden) -> str:
    keys = cols or [k for k in row if k != "entity_id"]
    return "\n".join(f"{k}: {'•••' if hidden(k) else cell(row.get(k), 500)}" for k in keys
                     if cols or row.get(k) not in (None, "", [], {}))
