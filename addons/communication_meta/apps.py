from omni.apps import OmniModuleConfig


class CommunicationMetaConfig(OmniModuleConfig):
    default = True
    name = "addons.communication_meta"
    label = "omni_communication_meta"
    verbose_name = "WhatsApp Business and Meta connector"

    def ready(self):
        super().ready()
        from modules.communication import services as com

        from . import checks  # noqa: F401 — registers the configuration checks
        from .services import guard_window, send_outbound

        if guard_window not in com.SEND_GUARDS:
            com.SEND_GUARDS.append(guard_window)
        if send_outbound not in com.SENDERS:
            com.SENDERS.append(send_outbound)
