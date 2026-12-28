from omni.apps import OmniModuleConfig


class NotificationsPushConfig(OmniModuleConfig):
    default = True
    name = "addons.notifications_push"
    label = "omni_notifications_push"
    verbose_name = "Notifications sur l'appareil"

    def ready(self):
        super().ready()
        from . import services  # noqa: F401 — signals
