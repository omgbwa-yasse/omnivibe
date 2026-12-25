from omni.apps import OmniModuleConfig


class UsersConfig(OmniModuleConfig):
    default = True
    name = "modules.users"
    label = "omni_users"
    verbose_name = "Users and access"

    def ready(self):
        super().ready()
        from . import settings  # noqa: F401 — configuration check C01
