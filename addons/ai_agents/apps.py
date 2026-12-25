from omni.apps import OmniModuleConfig


class AiAgentsConfig(OmniModuleConfig):
    default = True
    name = "addons.ai_agents"
    label = "omni_ai_agents"
    verbose_name = "Scheduled AI agents"

    def ready(self):
        super().ready()
        from modules.ai_assistant import mentions as ai_mentions

        from . import mentions

        if mentions.system_line not in ai_mentions.LINE_HOOKS:
            ai_mentions.LINE_HOOKS.append(mentions.system_line)
            ai_mentions.SUGGEST_HOOKS.append(mentions.suggestions)
        try:
            from modules.ai_gateway import mentions as gw
        except ImportError:  # module 140 absent: tagging works in the assistant only
            return
        if mentions.tags not in gw.TAGGERS:
            gw.TAGGERS.append(mentions.tags)
