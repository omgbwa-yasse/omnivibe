from omni.apps import OmniModuleConfig


class PurchasesStockConfig(OmniModuleConfig):
    default = True
    name = "addons.purchases_stock"
    label = "omni_purchases_stock"
    verbose_name = "Restocking"

    def ready(self):
        super().ready()
        from omni.events import bus

        from . import services
        bus.subscribe("stock.below_minimum", services.on_below_minimum)
