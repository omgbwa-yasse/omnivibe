from omni.apps import OmniModuleConfig


class QualityConfig(OmniModuleConfig):
    default = True
    name = "modules.quality"
    label = "omni_quality"
    verbose_name = "Quality"

    def ready(self):
        super().ready()
        from omni.search import register

        from . import settings as _settings  # noqa: F401 — usage locks and checks C01–C04
        from .indicators import install as install_indicators
        from .search import provider
        register("quality", provider)  # global search (module 122)
        install_indicators()  # dashboards (module 37)
