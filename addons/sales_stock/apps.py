from omni.apps import OmniModuleConfig


class SalesStockConfig(OmniModuleConfig):
    default = True
    name = "addons.sales_stock"
    label = "omni_sales_stock"
    verbose_name = "Sales → stock link"

    def ready(self):
        super().ready()
        from omni.events import bus

        from . import services
        bus.subscribe("invoice.posted", services.on_invoice_posted)
        bus.subscribe("invoice.cancelled", services.on_invoice_cancelled)
