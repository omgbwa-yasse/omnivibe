from omni.apps import OmniModuleConfig


class FixedAssetsConfig(OmniModuleConfig):
    default = True
    name = "modules.fixed_assets"
    label = "omni_fixed_assets"
    verbose_name = "Fixed assets"

    def ready(self):
        super().ready()
        from omni.events import bus

        from . import settings  # noqa: F401 — configuration checks

        bus.subscribe("accounting.defaults_installed", _install_defaults)   # module 25 chart now exists


def _install_defaults(_event, payload):
    from .defaults import install

    install(payload["entity_id"])
