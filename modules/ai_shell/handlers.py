"""Module 139 registers its two tools for the assistant (module 8) and the compact exposure of tools."""

from omni import ai_tools

from .ai_tools import register_tools


def _exposure(entity_id: int, tools):
    """With P06, the assistant receives only `omni` and `omni_write` (the other tools stay reachable by `run`)."""
    from omni.core.activation import is_enabled

    from .services import setting
    if entity_id and is_enabled("ai_shell", entity_id) and setting("compact_assistant", entity_id):
        return [t for t in tools if t.name in ("omni", "omni_write", "memory")]
    return tools


register_tools()
ai_tools.set_exposure(_exposure)
