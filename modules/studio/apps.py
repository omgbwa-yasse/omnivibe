from omni.apps import OmniModuleConfig


class StudioConfig(OmniModuleConfig):
    default = True
    name = "modules.studio"
    label = "omni_studio"
    verbose_name = "Omni Studio"

    def ready(self):
        super().ready()
        from omni.search import register

        from .services import register_ai_tools, search_provider
        register("studio", search_provider)     # searchable fields of Studio objects (module 122)
        register_ai_tools()                     # generic AI tools on Studio objects (module 8)
