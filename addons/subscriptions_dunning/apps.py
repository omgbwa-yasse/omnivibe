from omni.apps import OmniModuleConfig


class SubscriptionsDunningConfig(OmniModuleConfig):
    default = True
    name = "addons.subscriptions_dunning"
    label = "omni_subscriptions_dunning"
    verbose_name = "Dunning of unpaid subscriptions"

    def ready(self):
        super().ready()
        from omni.events import bus

        from . import services

        bus.subscribe("invoice.paid", services.on_paid)
