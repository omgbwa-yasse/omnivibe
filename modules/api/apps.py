from omni.apps import OmniModuleConfig


class ApiConfig(OmniModuleConfig):
    default = True
    name = "modules.api"
    label = "omni_api"
    verbose_name = "API and integrations"

    def ready(self):
        super().ready()
        from omni.events import bus

        from .webhooks import on_event
        bus.subscribe_all(on_event)        # every event → interested webhooks of the entity
