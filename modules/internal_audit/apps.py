from omni.apps import OmniModuleConfig


class InternalAuditConfig(OmniModuleConfig):
    default = True
    name = "modules.internal_audit"
    label = "omni_internal_audit"
    verbose_name = "Internal audit"

    def ready(self):
        super().ready()
        from omni.search import register

        from . import settings as _settings  # noqa: F401 — usage lock and checks C01–C04
        from .indicators import install as install_indicators
        from .search import provider
        register("internal_audit", provider)  # global search (module 122)
        install_indicators()  # dashboards (module 37)
