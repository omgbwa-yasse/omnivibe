from omni.apps import OmniModuleConfig


class CollectionsSmsConfig(OmniModuleConfig):
    default = True
    name = "addons.collections_sms"
    label = "omni_collections_sms"
    verbose_name = "Collections SMS and WhatsApp reminders"

    def ready(self):
        super().ready()
        from omni.events import bus

        from . import services
        bus.subscribe("collections.reminder_sent", services.on_reminder_sent)
