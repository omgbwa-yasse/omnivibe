from omni.apps import OmniModuleConfig


class WebmailMailRegistryConfig(OmniModuleConfig):
    default = True
    name = "addons.webmail_mail_registry"
    label = "omni_webmail_mail_registry"
    verbose_name = "E-mail to mail registry"

    def ready(self):
        super().ready()
        from omni.events import bus

        from . import services

        bus.subscribe("webmail.message.received", services.on_received)
