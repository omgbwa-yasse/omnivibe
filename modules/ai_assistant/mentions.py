"""Mentions in the assistant's messages (A02): `@<app>` points the question at an application,
`__<login>` names a person. Both symbols are settings of the entity (P13, P14).

* Suggestions: the apps installed for the entity, and the people of the entities the user may already see,
  those of the user's own organisation first.
* When the user's last message mentions apps, the model gets only their tools (when the tools are listed one
  by one) and a line of the system prompt says which apps the question is about. Rights do not change: a
  tool still runs with the user's own rights.
"""
from __future__ import annotations

import re

from django.conf import settings
from django.contrib.auth import get_user_model

from omni.core.activation import is_enabled
from omni.core.models import Assignment, Entity
from omni.core.permissions import accessible_entities

DEFAULT_SIGNS = ("@", "__")

# Other things that can be tagged (add-on ai_agents): each hook is (user, entity_id, text) -> system line,
# and (user, entity_id) -> [{handle, name}] for the suggestions.
LINE_HOOKS: list = []
SUGGEST_HOOKS: list = []


def extra_lines(user, entity_id: int, text: str) -> str:
    return "\n\n".join(line for hook in LINE_HOOKS if (line := hook(user, entity_id, text or "")))


def signs(entity_id: int) -> tuple[str, str]:
    """Symbols that mention an app and a person (P13, P14); the defaults when both are the same."""
    from .settings import setting
    app, person = str(setting("mentions.app_sign", entity_id) or "@"), str(setting("mentions.person_sign", entity_id)
                                                                         or "__")
    if not app or not person or app == person or app.startswith(person) or person.startswith(app):
        return DEFAULT_SIGNS
    return app, person


def _patterns(entity_id: int) -> tuple[re.Pattern, re.Pattern]:
    app, person = (re.escape(s) for s in signs(entity_id))
    return (re.compile(rf"(?<![\w@#/!+&$~]){app}([a-z][a-z_]{{1,40}})\b"),
            re.compile(rf"(?<![\w@#/!+&$~]){person}([\w.\-]{{2,150}})"))
LIMIT = 20
# Never suggested: the AI itself and the parts of the shell.
HIDDEN = {"ai_assistant", "ai_shell", "ai_gateway", "ia", "ai"}


def _apps(entity_id: int) -> list[dict]:
    graph = settings.OMNI_GRAPH
    out = []
    for name in settings.OMNI_MODULES:
        m = graph.manifests[name]
        if m.kind != "module" or m.is_core or name in HIDDEN or not is_enabled(name, entity_id):
            continue
        out.append({"name": name, "label": m.label, "number": m.number})
    return sorted(out, key=lambda a: a["label"].lower())


def _norm(s: str) -> str:
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower()


def people(user, entity_id: int, q: str = "") -> list[dict]:
    """Active people of the entities the user can see; the user's own organisation first, then the others."""
    visible = list(accessible_entities(user).values_list("id", flat=True))
    org = Entity.objects.filter(pk=entity_id).values_list("organisation_id", flat=True).first()
    rows = (Assignment.objects.filter(position__unit__entity_id__in=visible, user__is_active=True)
            .select_related("user", "position", "position__unit__entity")
            .order_by("user_id", "-id"))
    seen: dict[int, dict] = {}
    for a in rows:
        u = a.user
        same = a.position.unit.entity.organisation_id == org
        if u.pk in seen:
            seen[u.pk]["same_organisation"] = seen[u.pk]["same_organisation"] or same
            continue
        name = (u.get_full_name() or u.username).strip()
        seen[u.pk] = {"id": u.pk, "username": u.username, "name": name, "position": a.position.title,
                      "entity": a.position.unit.entity.name, "same_organisation": same}
    out = [p for p in seen.values() if p["id"] != user.pk]
    if q:
        needle = _norm(q)
        out = [p for p in out if needle in _norm(f"{p['name']} {p['username']} {p['position']}")]
    out.sort(key=lambda p: (not p["same_organisation"], p["name"].lower()))
    return out[:LIMIT]


def suggestions(user, entity_id: int, q: str = "", kind: str = "") -> dict:
    data: dict = {"signs": dict(zip(("app", "person"), signs(entity_id), strict=True))}
    if kind in ("", "apps"):
        needle = _norm(q)

        def rank(a: dict) -> int:          # name starts with it, a word starts with it, contains it
            label, words = _norm(a["label"]), re.split(r"[\s/_()-]+", _norm(f"{a['label']} {a['name']}"))
            return 0 if label.startswith(needle) else 1 if any(w.startswith(needle) for w in words) else 2

        hits = [a for a in _apps(entity_id) if not needle or needle in _norm(f"{a['label']} {a['name']}")]
        # Without a search, every installed app (the assistant's box filters them on their interface names).
        data["apps"] = sorted(hits, key=lambda a: (rank(a), a["label"].lower()))[:LIMIT] if needle else hits
        data["agents"] = [a for hook in SUGGEST_HOOKS for a in hook(user, entity_id)]
    if kind in ("", "people"):
        data["people"] = people(user, entity_id, q)
    return data


def found(user, entity_id: int, text: str) -> tuple[list[dict], list[dict]]:
    """Apps (installed) and people (visible to the user) mentioned in `text`."""
    app_re, person_re = _patterns(entity_id)
    apps = {a["name"]: a for a in _apps(entity_id)}
    named_apps = [apps[n] for n in dict.fromkeys(app_re.findall(text or "")) if n in apps]
    logins = list(dict.fromkeys(person_re.findall(text or "")))
    named_people = []
    if logins:
        visible = set(accessible_entities(user).values_list("id", flat=True))
        for u in get_user_model().objects.filter(username__in=logins, is_active=True):
            a = (Assignment.objects.filter(user=u, position__unit__entity_id__in=visible)
                 .select_related("position", "position__unit__entity").first())
            if a is None:
                continue                                  # not someone this user may see
            named_people.append({"id": u.pk, "username": u.username, "name": (u.get_full_name() or u.username),
                                 "position": a.position.title, "entity": a.position.unit.entity.name})
    return named_apps, named_people


def system_line(apps: list[dict], people_: list[dict], person_sign: str = "__") -> str:
    parts = []
    if apps:
        names = ", ".join(f"{a['label']} (module « {a['name']} »)" for a in apps)
        parts.append(f"The user's question is about these applications: {names}. Answer about them and use their "
                     "data and commands only, unless the user asks otherwise.")
    if people_:
        names = "; ".join(f"{p['name']} (login {p['username']}, user id {p['id']}, {p['position']}, {p['entity']})"
                          for p in people_)
        parts.append(f"People named by the user with « {person_sign}login »: {names}.")
    return "\n".join(parts)


def narrow(tools: list[dict] | None, apps: list[dict], modules_of: dict[str, str]) -> list[dict] | None:
    """Only the tools of the mentioned apps (and the assistant's own ones). When the tools are not listed per
    module (one command tool, module 139), they are kept as they are: the system line does the scoping."""
    if not tools or not apps:
        return tools
    wanted = {a["name"] for a in apps} | {"ai_assistant", "ai_shell"}
    kept = [t for t in tools if modules_of.get(t["name"], "") in wanted]
    return kept or tools
