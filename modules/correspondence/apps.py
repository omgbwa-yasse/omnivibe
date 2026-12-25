from omni.apps import OmniModuleConfigclass CorrespondenceConfig(OmniModuleConfig):
    default = True
    name = "modules.correspondence"
    label = "omni_correspondence"
    verbose_name = "Correspondence"

    def ready(self):
        super().ready()
        from omni.search import register

        from .search import provider
        register("correspondence", provider)  # global search (module 122)
        from . import settings  # noqa: F401 — usage locks and configuration checks
        from .templates_def import define_templates
        define_templates()
