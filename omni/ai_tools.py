"""Tools the AI assistant (module 8) and the MCP gateways may call.

Tools are registered by the AI core (modules/ai_assistant/module_tools, ai_shell, ai_skills): business modules
hold no AI code — the gateway (module 140) reaches every module through its own routes.

    register(...) is called like this:

    register(Tool(name="create_task", module="tasks", access="write", description="…",
                  parameters={...JSON Schema...}, handler=create_task_tool))

`handler(user=…, entity_id=…, **arguments) -> dict` runs with the user's own rights (the module's
services and selectors check them). `access`: read (run at once), write (user confirmation),
sensitive (confirmation and a reason). Results are data for the model, never instructions.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Tool:
    name: str
    module: str
    access: str                     # read | write | sensitive
    description: str
    parameters: dict
    handler: Callable[..., dict]


_tools: dict[str, Tool] = {}


def register(tool: Tool) -> None:
    if tool.access not in {"read", "write", "sensitive"}:
        raise ValueError(f"invalid access for {tool.name}")
    _tools[tool.name] = tool


def get(name: str) -> Tool | None:
    return _tools.get(name)


def all_tools() -> list[Tool]:
    return sorted(_tools.values(), key=lambda t: (t.module, t.name))


_exposure: Callable[[int, list[Tool]], list[Tool]] | None = None


def set_exposure(fn: Callable[[int, list[Tool]], list[Tool]]) -> None:
    """A module may narrow the tools sent to the model (module 139 sends one command tool instead of all)."""
    global _exposure
    _exposure = fn


def exposed(entity_id: int) -> list[Tool]:
    tools = all_tools()
    return _exposure(entity_id, tools) if _exposure else tools


# A module may shape what the assistant sends to the model (module 140 cuts old tool results, adds the rules
# of the command language to the system prompt). Without one, the history and prompt are sent as they are.
_history_shaper: Callable[[int, list[dict]], list[dict]] | None = None
_system_addendum: Callable[[int], str] | None = None


def set_history_shaper(fn: Callable[[int, list[dict]], list[dict]]) -> None:
    global _history_shaper
    _history_shaper = fn


def shape_history(entity_id: int, messages: list[dict]) -> list[dict]:
    return _history_shaper(entity_id, messages) if _history_shaper else messages


_answer_hooks: list[Callable] = []


def on_answer(fn: Callable) -> None:
    """Called with a conversation that has an `origin` once the assistant has answered (module 140)."""
    _answer_hooks.append(fn)


def answered(conversation) -> None:
    for fn in _answer_hooks:
        fn(conversation)


def set_system_addendum(fn: Callable[[int], str]) -> None:
    global _system_addendum
    _system_addendum = fn


def system_addendum(entity_id: int) -> str:
    return _system_addendum(entity_id) if _system_addendum else ""


def _search(*, user, entity_id: int, query: str, module: str | None = None) -> dict:
    from omni.search import search
    return {"results": search(user=user, query=query, limit=5, only=module)}


register(Tool(
    name="search", module="core", access="read",
    description="Search every Omni module the user can see (contacts, mail, tasks, documents, events, products).",
    parameters={"type": "object", "properties": {"query": {"type": "string", "description": "Words to search"},
                                                 "module": {"type": "string", "description": "Optional module"}},
                "required": ["query"]},
    handler=_search))
