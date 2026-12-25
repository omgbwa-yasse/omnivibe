from omni.apps import OmniModuleConfig


class MicrofinanceAgentAppConfig(OmniModuleConfig):
    default = True
    name = "addons.microfinance_agent_app"
    label = "omni_microfinance_agent_app"
    verbose_name = "Field collection agent app"

    def ready(self):
        super().ready()
        from .services import register
        register()
