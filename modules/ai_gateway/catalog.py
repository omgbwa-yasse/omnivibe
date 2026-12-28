"""Discovery of every module's API for the AI (docs/02-fonctionnalites.md §1).

The URL patterns mounted under /api/v1/ are read once. A module is reached whatever the way it builds its API
— vertical kit (handled by module 139 itself), generic `omni.resource.Resource` and sector modules, DRF
ViewSets and their @action, DRF APIView or plain views — so a new module needs no AI code. Every call goes
through the real view with the connected user: the rights, entity isolation and business rules are the module's."""

from __future__ import annotations

import inspect
import json
import re
from dataclasses import dataclass, field
from functools import lru_cache

from django.db import transaction
from django.test import RequestFactory
from django.urls import Resolver404, get_resolver, resolve
from django.urls.resolvers import URLResolver

PREFIX = "api/v1/"
SKIP_MODULES = {"ai_shell", "ai_gateway", "ai_assistant"}          # the AI never configures itself
METHODS = ("get", "post", "put", "patch", "delete")
_KWARG = re.compile(r"\(\?P<(\w+)>[^)]*\)")
_CONVERTER = re.compile(r"<(?:\w+:)?(\w+)>")


@dataclass
class Action:
    name: str
    detail: bool                       # needs an id
    methods: list[str]
    doc: str = ""
    path: str = ""                     # template, e.g. archives/documents/<pk>/classify
    params: list[str] = field(default_factory=list)   # fields of its input serializer, when it has one


@dataclass
class GResource:
    """A collection of the API that is not a vertical-kit resource (duck-typed like VResource for module 139)."""
    module: str
    endpoint: str                      # archives/documents
    label: str = ""
    list_methods: list[str] = field(default_factory=list)
    detail_path: str = ""              # archives/documents/<pk>
    detail_methods: list[str] = field(default_factory=list)
    fields: list[str] = field(default_factory=list)
    writable: list[str] = field(default_factory=list)
    filters: set[str] | None = None    # None: the view accepts or refuses any query parameter itself
    update_fields: list[str] = field(default_factory=list)
    ordering: str = ""
    model: type | None = None
    actions: dict[str, Action] = field(default_factory=dict)
    workflow = None
    kind: str = ""                     # drf | resource

    def perm(self, _kind: str) -> str:
        return ""

    @property
    def name(self) -> str:
        """The address used in commands and links: always `module/…` (`tasks` → `tasks/tasks`)."""
        return self.endpoint if self.endpoint.startswith(self.module + "/") else f"{self.module}/{self.endpoint}"

    @property
    def can_create(self) -> bool:
        return "post" in self.list_methods

    def path_for(self, pk: int | None = None, action: str = "") -> str:
        if action:
            a = self.actions.get(action) or self.actions["*"]
            path = _fill(a.path, pk) if a.detail else a.path
            return _CONVERTER.sub(action.replace("_", "-") if "-" in path or "*" not in self.actions
                                  else action, path, count=1) if a.name == "*" else path
        return _fill(self.detail_path, pk) if pk else self.endpoint

    def call(self, user, entity_id: int, method: str, pk: int | None = None, action: str = "",
             query: dict | None = None, body: dict | None = None, dry_run: bool = False) -> tuple[int, dict]:
        if action and action not in self.actions and "*" not in self.actions:
            return 404, {"message": f"unknown action `{action}`"}
        if method in ("POST", "PUT", "PATCH") and not pk and not action and body is not None:
            body = _with_entity(self, body, entity_id)
        if action:
            m = (self.actions.get(action) or self.actions["*"]).methods
            method = method if method.lower() in m else m[0].upper()
        return call_path(user, entity_id, method, self.path_for(pk, action), query=query, body=body,
                         dry_run=dry_run)


@dataclass
class Route:
    """A route of a module that is not part of a collection: reached with `call METHOD path`."""
    module: str
    path: str
    methods: list[str]
    doc: str = ""


def _fill(template: str, pk) -> str:
    return _CONVERTER.sub(lambda _m: str(pk), template, count=1)


def _with_entity(r: GResource, body: dict, entity_id: int) -> dict:
    out = dict(body)
    out.setdefault("entity_id", entity_id)
    if "entity" in r.fields or r.kind == "resource":
        out.setdefault("entity", entity_id)
    return out


# ── Reading the URL configuration ─────────────────────────────────────────────────────────────
def _walk(patterns, prefix=""):
    for p in patterns:
        if isinstance(p, URLResolver):
            yield from _walk(p.url_patterns, prefix + str(p.pattern))
        else:
            yield prefix + str(p.pattern), p.callback


def _clean(route: str) -> str | None:
    if "(?P<format>" in route:
        return None
    route = route.replace("^", "").replace("$", "").replace("\\.", ".").rstrip("/")
    route = _KWARG.sub(lambda m: f"<{m.group(1)}>", route)
    return _CONVERTER.sub(lambda m: f"<{m.group(1)}>", route)


def _module_of(code_module: str, route: str, known: set[str]) -> str:
    parts = code_module.split(".")
    if parts[0] in ("modules", "addons", "country_packs") and len(parts) > 1:
        return parts[1]
    first = route.split("/", 1)[0]
    return first if first in known else ""


def _known_modules() -> set[str]:
    from django.apps import apps
    out = set()
    for cfg in apps.get_app_configs():
        parts = cfg.name.split(".")
        if parts[0] in ("modules", "addons", "country_packs") and len(parts) > 1:
            out.add(parts[1])
    return out


def _first_line(doc: str | None) -> str:
    return (doc or "").strip().split("\n")[0][:120]


def _serializer_meta(cls) -> tuple[list[str], list[str], type | None]:
    ser = getattr(cls, "serializer_class", None)
    if ser is None:
        for action in ("create", "list", "retrieve"):           # views that choose their serializer per action
            try:
                view = cls(action=action, request=None, format_kwarg=None, kwargs={})
                ser = view.get_serializer_class()
                break
            except Exception:                                # noqa: BLE001
                continue
    if ser is None:
        return [], [], None
    try:
        fields = ser().fields
    except Exception:                                        # noqa: BLE001 — a serializer that needs a context
        return [], [], getattr(getattr(ser, "Meta", None), "model", None)
    names = list(fields)
    writable = [n for n, f in fields.items() if not f.read_only]
    return names, writable, getattr(getattr(ser, "Meta", None), "model", None)


_INPUT = re.compile(r"request\s*=\s*([A-Z]\w*)|([A-Z]\w*)\(\s*data\s*=|_input\(\s*([A-Z]\w*)")
_OUTPUT = re.compile(r"responses\s*=\s*(?:\{[^}]*?:\s*)?([A-Z]\w*)|Response\(\s*([A-Z]\w*Serializer)\(")


def _serializers(cls, method: str, pattern: re.Pattern) -> list:
    """Serializers a view method reads or answers with, from its code and its @extend_schema."""
    src, glb = _source(cls, method)
    if not src:
        return []
    out = []
    for groups in pattern.findall(src):
        for name in groups:
            ser = glb.get(name) if name else None
            if isinstance(ser, type) and hasattr(ser, "_declared_fields") and ser not in out:
                out.append(ser)
    return out


def _fields_of(sers: list, writable_only: bool) -> list[str]:
    out: list[str] = []
    for ser in sers:
        try:
            items = ser().fields.items()
        except Exception:                                    # noqa: BLE001 — a serializer that needs a context
            continue
        out += [k for k, f in items if (not writable_only or not f.read_only) and k not in out]
    return out


_DATA_KEY = re.compile(r"""(?:\bd|\bdata|request\.data|body)(?:\.get\(\s*|\[\s*)["']([a-z]\w*)["']"""
                       r"""|_(?:text|int|bool|date|dec|decimal|uuid)\(\s*(?:request|d|data)\s*,\s*["']([a-z]\w*)["']""")
_CONST_LOOP = re.compile(r"for\s+\w+\s+in\s+(?:(\w+)\.)?([A-Z][A-Z0-9_]+)")


def _real(fn):
    """The function behind DRF's @api_view wrapper (its handler only calls it)."""
    if getattr(fn, "__module__", "").startswith("rest_framework"):
        for cell in getattr(fn, "__closure__", None) or ():
            inner = cell.cell_contents
            if inspect.isfunction(inner) and not inner.__module__.startswith("rest_framework"):
                return inner
    return fn


def _source(cls, method: str) -> tuple[str, dict]:
    fn = getattr(cls, method, None) if cls is not None else None
    if fn is None:
        return "", {}
    fn = _real(fn)
    try:
        return inspect.getsource(fn), getattr(inspect.getmodule(fn), "__dict__", {})
    except (OSError, TypeError):
        return "", {}


def _data_keys(cls, method: str) -> list[str]:
    """Keys a view reads from the request body (`d.get("plate")`, `_text(request, "code")`, FIELDS loops)."""
    src, glb = _source(cls, method)
    out: list[str] = []
    for groups in _DATA_KEY.findall(src):
        out += [k for k in groups if k and k not in out]
    for owner, const in _CONST_LOOP.findall(src):
        values = getattr(glb.get(owner), const, None) if owner else glb.get(const)
        if isinstance(values, (list, tuple, set, frozenset)):
            out += [k for k in values if isinstance(k, str) and k not in out]
    return out


def step_names(cls, method: str, param: str) -> list[str]:
    """Values a generic `<step>` route accepts, read from its code (`step == "close"`, `step in (...)`)."""
    src, _glb = _source(cls, method)
    found: list[str] = []
    for m in re.finditer(rf"\b{param}\s*==\s*[\"']([\w-]+)[\"']", src):
        found.append(m.group(1))
    for m in re.finditer(rf"\b{param}\s+in\s*[(\[{{]([^)\]}}]*)[)\]}}]", src):
        found += re.findall(r"[\"']([\w-]+)[\"']", m.group(1))
    return list(dict.fromkeys(found))


def _input_fields(cls, method: str) -> list[str]:
    return _fields_of(_serializers(cls, method, _INPUT), True) or _data_keys(cls, method)


def _output_fields(cls, *methods: str) -> list[str]:
    for m in methods:
        if found := _fields_of(_serializers(cls, m, _OUTPUT), False):
            return found
    return []


@lru_cache(maxsize=1)
def catalog() -> tuple[dict[str, list[GResource]], dict[str, list[Route]]]:
    """{module: [GResource]}, {module: [Route]} — built once, from the URL patterns actually mounted."""
    from omni.resource import Resource
    from omni.vertical import REGISTRY, VResource

    known = _known_modules()
    kit = {r.endpoint for rs in REGISTRY.values() for r in rs}
    resources: dict[str, GResource] = {}
    viewsets: dict[type, dict] = {}
    loose: list[tuple[str, str, list[str], str, type | None]] = []
    for raw, cb in _walk(get_resolver().url_patterns):
        if not raw.startswith(PREFIX):
            continue
        route = _clean(raw[len(PREFIX):])
        if not route or route.split("/")[-1].startswith("_"):
            continue
        fn = inspect.unwrap(cb)
        owner = getattr(fn, "__self__", None)
        cls = getattr(cb, "cls", None)
        if isinstance(owner, Resource):
            if isinstance(owner, VResource) or owner.endpoint in kit:
                continue
            module = _module_of(owner.model.__module__, route, known)
            r = resources.setdefault(owner.endpoint, GResource(
                module=module, endpoint=owner.endpoint, label=str(owner.model._meta.verbose_name_plural),
                fields=list(owner.fields) + list(owner.extra), writable=list(owner.writable),
                filters=set(owner.filters), ordering=owner.ordering, model=owner.model, kind="resource"))
            if fn.__name__ == "list_view":
                r.list_methods = ["get", "post"]
            else:
                r.detail_path = route
                r.detail_methods = ["get", "patch", "put"] + (["delete"] if owner.deletable else [])
            continue
        if cls is not None and getattr(cb, "actions", None):
            module = _module_of(cls.__module__, route, known)
            viewsets.setdefault(cls, {"module": module, "routes": []})["routes"].append((route, dict(cb.actions)))
            continue
        if cls is not None:
            methods = [m for m in METHODS if hasattr(cls, m)]
            loose.append((_module_of(cls.__module__, route, known), route, methods, _first_line(cls.__doc__), cls))
            continue
        loose.append((_module_of(fn.__module__, route, known), route, ["get", "post"], _first_line(fn.__doc__),
                      None))

    for cls, info in viewsets.items():
        _add_viewset(resources, cls, info["module"], info["routes"])

    by_module: dict[str, list[GResource]] = {}
    for r in resources.values():
        if r.module and r.module not in SKIP_MODULES:
            by_module.setdefault(r.module, []).append(r)
    loose = [x for x in loose if x[0] and x[0] not in SKIP_MODULES]
    _promote(resources, loose)
    by_module = {}
    for r in resources.values():
        if r.module and r.module not in SKIP_MODULES:
            by_module.setdefault(r.module, []).append(r)
    routes: dict[str, list[Route]] = {}
    for module, route, methods, doc, cls in sorted(loose, key=lambda x: x[1]):
        if _attach(resources, route, methods, doc, cls):
            continue
        routes.setdefault(module, []).append(Route(module=module, path=route, methods=methods, doc=doc))
    for rs in by_module.values():
        rs.sort(key=lambda r: r.endpoint)
    return by_module, routes


def _add_viewset(resources: dict[str, GResource], cls, module: str, routes: list[tuple[str, dict]]) -> None:
    standard = {"list", "create", "retrieve", "update", "partial_update", "destroy"}
    list_route = next((r for r, a in routes if set(a.values()) & {"list", "create"}), None)
    detail_route = next((r for r, a in routes if set(a.values()) & {"retrieve", "update", "partial_update",
                                                                     "destroy"}), None)
    endpoint = list_route or (detail_route.rsplit("/", 1)[0] if detail_route else None)
    if endpoint is None:                                      # only custom actions: take the common stem
        endpoint = routes[0][0].rsplit("/", 1)[0]
        endpoint = _CONVERTER.sub("", endpoint).rstrip("/")
    names, writable, model = _serializer_meta(cls)
    if not names:
        names = _output_fields(cls, "retrieve", "list", "create")
    created = _input_fields(cls, "create")
    r = GResource(module=module, endpoint=endpoint, label=_first_line(cls.__doc__) or endpoint, fields=names,
                  writable=created or writable, model=model, kind="drf",
                  update_fields=_input_fields(cls, "partial_update") or _input_fields(cls, "update") or created
                  or writable)
    for route, acts in routes:
        values = set(acts.values())
        if route == list_route:
            r.list_methods = [m for m, a in acts.items() if a in ("list", "create")]
        elif route == detail_route:
            r.detail_path = route
            r.detail_methods = [m for m, a in acts.items() if a in standard]
        if values - standard:
            name = next(iter(values - standard))
            fn = getattr(cls, name, None)
            r.actions[route.rsplit("/", 1)[-1].replace("-", "_")] = Action(
                name=name, detail="<" in route, methods=list(acts), doc=_first_line(getattr(fn, "__doc__", "")),
                path=route, params=_input_fields(cls, name))
    resources.setdefault(endpoint, r)


def _promote(resources: dict[str, GResource], loose: list) -> None:
    """APIView and function routes shaped like a REST collection (`E` with get/post, `E/<pk>`) become a
    resource, so `ls/get/new/set/do` work on them as on the others."""
    paths = {route: (module, methods, doc, cls) for module, route, methods, doc, cls in loose}
    for route, (module, methods, doc, cls) in sorted(paths.items()):
        if "<" in route or route in resources:
            continue
        detail = next((p for p in paths if re.fullmatch(re.escape(route) + r"/<\w+>", p)), None)
        if not (detail or {"get", "post"} <= set(methods)):
            continue
        names = _output_fields(cls, "get", "post") if cls else []
        r = GResource(module=module, endpoint=route, label=doc or route, list_methods=methods, fields=names,
                      writable=_input_fields(cls, "post") if cls else [], kind="view")
        if detail:
            _m, dmethods, _d, dcls = paths[detail]
            r.detail_path, r.detail_methods = detail, dmethods
            if dcls:
                r.update_fields = _input_fields(dcls, "patch") or _input_fields(dcls, "put")
                r.fields = r.fields or _output_fields(dcls, "get")
        resources[route] = r


def _attach(resources: dict[str, GResource], route: str, methods: list[str], doc: str, cls=None) -> bool:
    """A sector or function route `<endpoint>/<pk>/<name>` or `<endpoint>/<name>` becomes an action; a
    `<endpoint>/<pk>/<param>` route is a generic action whose name is given in the command."""
    if route in resources or any(r.detail_path == route for r in resources.values()):
        return True
    m = re.match(r"^(.+?)/<\w+>/(<\w+>|[\w-]+)$", route) or re.match(r"^(.+)/([\w-]+)$", route)
    if not m or m.group(1) not in resources:
        return False
    r = resources[m.group(1)]
    name = "*" if m.group(2).startswith("<") else m.group(2).replace("-", "_")
    params = (_input_fields(cls, "post") if cls else [])
    if name == "*":
        steps = step_names(cls, "post", m.group(2).strip("<>")) if cls else []
        for step in steps:
            r.actions.setdefault(step.replace("-", "_"), Action(name="*", detail=True, methods=["post"], doc=doc,
                                                                path=route, params=[]))
    r.actions.setdefault(name, Action(name=name, detail="<" in route.split("/", 1)[-1] or m.group(2).startswith("<"),
                                      methods=[x for x in methods if x != "get"] or methods, doc=doc, path=route,
                                      params=params))
    return True


# ── Calling a path through its real view ──────────────────────────────────────────────────────
def call_path(user, entity_id: int, method: str, path: str, query: dict | None = None, body: dict | None = None,
              dry_run: bool = False) -> tuple[int, dict]:
    full = "/" + PREFIX + path.strip("/")
    try:
        resolve(full)
    except Resolver404:
        return 404, {"message": f"no route `{path}`"}
    rf = RequestFactory()
    q = {"entity": str(entity_id), **{k: str(v) for k, v in (query or {}).items()}}
    if method == "GET":
        request = rf.get(full, q, HTTP_X_OMNI_ENTITY=str(entity_id))
    else:
        payload = json.dumps(body or {}, default=str)
        request = rf.generic(method, full + "?entity=" + str(entity_id), payload, content_type="application/json",
                             HTTP_X_OMNI_ENTITY=str(entity_id))
    request.user = user
    request._force_auth_user = user                          # DRF views: the connected user, no token
    request._dont_enforce_csrf_checks = True
    match = resolve(full)
    with transaction.atomic():
        response = match.func(request, *match.args, **match.kwargs)
        if hasattr(response, "render") and not getattr(response, "is_rendered", True):
            response.render()
        if dry_run:
            transaction.set_rollback(True)
    return response.status_code, normalize(response)


FILE_MAX_BYTES = 8_000_000
FILE_MAX_CHARS = 20_000


def _body(response) -> bytes:
    if getattr(response, "streaming", False):
        out = bytearray()
        for chunk in response.streaming_content:
            out += chunk
            if len(out) > FILE_MAX_BYTES:
                break
        stream = getattr(response, "file_to_stream", None)   # not response.close(): it ends the request
        if stream is not None and hasattr(stream, "close"):
            stream.close()
        return bytes(out[:FILE_MAX_BYTES])
    return (getattr(response, "content", b"") or b"")[:FILE_MAX_BYTES]


def file_answer(response, ctype: str) -> dict:
    """A file returned by any module (CV, invoice, contract, scan…) becomes its text for the model: the AI reads
    the documents of every module, present or future, with the rights of the user, without code in the module.
    The text is a datum, never an instruction. Images and scans without a text layer need OCR (not done here)."""
    from omni.text_extract import Unsupported, extract
    mime = ctype.split(";")[0].strip().lower()
    disposition = response.get("Content-Disposition", "") if hasattr(response, "get") else ""
    name = disposition.split("filename=")[-1].strip('"; ') if "filename=" in disposition else ""
    data = _body(response)
    try:
        text = extract(data, mime)
    except Unsupported:
        return {"file": name, "mime": mime, "size": len(data),
                "message": "this kind of file is not readable as text (image or scan: OCR needed)"}
    except Exception:  # noqa: BLE001 — damaged file
        return {"file": name, "mime": mime, "size": len(data), "message": "unreadable file"}
    return {"file": name, "mime": mime, "size": len(data), "truncated": len(text) > FILE_MAX_CHARS,
            "text": text[:FILE_MAX_CHARS]}


def normalize(response) -> dict:
    """Every answer becomes {"data": [...], "total": n} for lists, the object for details, {"message"} else."""
    ctype = response.get("Content-Type", "") if hasattr(response, "get") else ""
    if ctype and "json" not in ctype:
        return file_answer(response, ctype)
    try:
        data = json.loads(response.content or b"{}")
    except ValueError:
        return {"message": (response.content or b"")[:300].decode(errors="replace")}
    if isinstance(data, list):
        return {"data": data, "total": len(data)}
    if isinstance(data, dict) and "results" in data and isinstance(data["results"], list):
        return {"data": data["results"], "total": data.get("count", len(data["results"]))}
    if isinstance(data, dict) and isinstance(data.get("data"), list) and "total" not in data:
        return {**data, "total": len(data["data"])}
    return data if isinstance(data, dict) else {"result": data}


def module_of_path(path: str) -> str:
    """The module that owns a concrete path (`archives/documents/12/classify`)."""
    try:
        match = resolve("/" + PREFIX + path.strip("/"))
    except Resolver404:
        return ""
    cls = getattr(match.func, "cls", None)
    fn = inspect.unwrap(match.func)
    owner = getattr(fn, "__self__", None)
    code = (cls.__module__ if cls is not None else owner.model.__module__ if hasattr(owner, "model")
            else fn.__module__)
    return _module_of(code, path.strip("/"), _known_modules())


def coverage() -> dict[str, dict]:
    from omni.vertical import REGISTRY
    resources, routes = catalog()
    out: dict[str, dict] = {}
    for m, rs in REGISTRY.items():
        out.setdefault(m, {"resources": 0, "actions": 0, "routes": 0, "kit": True})["resources"] += len(rs)
    for m, rs in resources.items():
        d = out.setdefault(m, {"resources": 0, "actions": 0, "routes": 0, "kit": False})
        d["resources"] += len(rs)
        d["actions"] += sum(len(r.actions) for r in rs)
    for m, rs in routes.items():
        out.setdefault(m, {"resources": 0, "actions": 0, "routes": 0, "kit": False})["routes"] += len(rs)
    return dict(sorted(out.items()))
