from omni.apps import OmniModuleConfig


class OrganizationsConfig(OmniModuleConfig):
    default = True
    name = "modules.organizations"
    label = "omni_organizations"
    verbose_name = "Organizations"

    def ready(self):
        super().ready()
        from . import settings  # noqa: F401 — configuration checks C01, C02
