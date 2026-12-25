from omni.apps import OmniModuleConfig


class NotificationsConfig(OmniModuleConfig):
    default = True
    name = "modules.notifications"
    label = "omni_notifications"
    verbose_name = "Notifications"

    def ready(self):
        super().ready()
        from .ai_tools import register_tools
        register_tools()  # AI tools (module 8)
        from . import settings  # noqa: F401 — configuration check C01
        from .handlers import register
        register()
        from .activity import register as register_activity
        register_activity()  # activity feed of every application
