from omni.apps import OmniModuleConfig


class HelpdeskEmailWhatsappConfig(OmniModuleConfig):
    default = True
    name = "addons.helpdesk_email_whatsapp"
    label = "omni_helpdesk_email_whatsapp"
    verbose_name = "Helpdesk tickets from email and WhatsApp"

    def ready(self):
        super().ready()
        from omni.events import bus

        from . import services
        bus.subscribe("communication.message.received", services.on_message_received)
        bus.subscribe("helpdesk.comment_added", services.on_comment_added)
        bus.subscribe("helpdesk.ticket_resolved", services.on_ticket_resolved)
