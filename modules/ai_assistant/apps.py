from omni.apps import OmniModuleConfig


class AiAssistantConfig(OmniModuleConfig):
    default = True
    name = "modules.ai_assistant"
    label = "omni_ai_assistant"
    verbose_name = "AI assistant"

    def ready(self):
        super().ready()
        from .module_tools import register_all
        register_all()  # native tools of the AI core for the business modules
        from django.db.models.signals import post_save

        from modules.documents.registry import define
        from omni.core.models import Entity

        from . import (
            drivers,  # noqa: F401 — built-in provider drivers
            settings,  # noqa: F401 — checks C01–C02
        )
        from .defaults import SYSTEM_PROMPT
        define("ai_system_prompt", module="ai_assistant", name="Assistant IA — consignes système",
               subject="", body=SYSTEM_PROMPT, fields={}, sample={})
        post_save.connect(_install, sender=Entity, dispatch_uid="ai_assistant_defaults")
        _register_memory_tool()
        _register_skill_tool()


def _register_memory_tool():
    """v0.2: the personal memory, reached by the model with short commands (RG11)."""
    from omni.ai_tools import Tool, register

    from . import memory

    def handler(*, user, entity_id: int, command: str = "mem") -> dict:
        return {"output": memory.run(user=user, entity_id=entity_id, command=command)}

    register(Tool(
        name="memory", module="ai_assistant", access="read", handler=handler,
        description=("Your memory of the user (theirs only). `mem` (categories), `mem ls <category>` (titles), "
                     "`mem find \"words\"`, `mem get <id>` (content), `mem add category=… title=\"…\" text=\"…\" "
                     "[kind=fact|preference|decision|task]`, `mem set <id> …`, `mem forget <id>`. One per line. "
                     "Read the titles before opening contents."),
        parameters={"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}))


def _register_skill_tool():
    """Skills: the model reads the instructions of the one that fits the request."""
    from omni.ai_tools import Tool, register

    from . import skills

    def handler(*, user, entity_id: int, command: str = "skill") -> dict:
        return {"output": skills.run(user=user, entity_id=entity_id, command=command)}

    register(Tool(
        name="skill", module="ai_assistant", access="read", handler=handler,
        description=("Skills: instructions for recurring tasks. `skill` lists them, `skill get <name>` gives one. "
                     "Read the one that fits the request before answering, then follow it."),
        parameters={"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}))


def _install(sender, instance, created, **kwargs):
    if created:
        from .defaults import install_defaults
        install_defaults(instance.pk)
