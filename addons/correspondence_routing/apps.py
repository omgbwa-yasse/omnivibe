from omni.apps import OmniModuleConfig


class CorrespondenceRoutingConfig(OmniModuleConfig):
    default = True
    name = "addons.correspondence_routing"
    label = "omni_correspondence_routing"
    verbose_name = "Routing workflow"

    def ready(self):
        super().ready()
        from omni.events import bus

        from .services import EVENTS, safe_on_event
        for event in EVENTS:  # module 16's progress and delays, relayed on the mail
            bus.subscribe(event, safe_on_event)
