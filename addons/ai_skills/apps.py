from omni.apps import OmniModuleConfig


class AiSkillsConfig(OmniModuleConfig):
    default = True
    name = "addons.ai_skills"
    label = "omni_ai_skills"
    verbose_name = "AI writing skills"

    def ready(self):
        super().ready()
        from .ai_tools import register_tools

        register_tools()
        from modules.ai_assistant import skills

        from .library import provider

        skills.register_provider(provider)
