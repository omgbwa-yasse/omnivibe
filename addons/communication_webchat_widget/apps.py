from omni.apps import OmniModuleConfig


class CommunicationWebchatWidgetConfig(OmniModuleConfig):
    default = True
    name = "addons.communication_webchat_widget"
    label = "omni_communication_webchat_widget"
    verbose_name = "Web chat widget"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from modules.communication import services as com

        from .services import send_outbound
        if send_outbound not in com.SENDERS:
            com.SENDERS.append(send_outbound)
