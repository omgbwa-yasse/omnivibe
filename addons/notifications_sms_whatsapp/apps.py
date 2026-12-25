from omni.apps import OmniModuleConfig


class NotificationsSmsWhatsappConfig(OmniModuleConfig):
    default = True
    name = "addons.notifications_sms_whatsapp"
    label = "omni_notifications_sms_whatsapp"
    verbose_name = "SMS and WhatsApp notifications"

    def ready(self):
        super().ready()
        from modules.notifications import services as notif

        from .services import on_notification
        if on_notification not in notif.CHANNELS:
            notif.CHANNELS.append(on_notification)
