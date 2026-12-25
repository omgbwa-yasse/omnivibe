from omni.apps import OmniModuleConfig


class PrivacyConfig(OmniModuleConfig):
    default = True
    name = "modules.privacy"
    label = "omni_privacy"
    verbose_name = "Personal data protection"

    def ready(self):
        super().ready()
        from omni.search import register

        from . import settings as _settings  # noqa: F401 — usage lock and checks C01–C04
        from .indicators import install as install_indicators
        from .search import provider
        register("privacy", provider)  # global search (module 122)
        install_indicators()  # dashboards (module 37)
