from omni.apps import OmniModuleConfig


class StockValuationAccountingConfig(OmniModuleConfig):
    default = True
    name = "addons.stock_valuation_accounting"
    label = "omni_stock_valuation_accounting"
    verbose_name = "Stock valuation in accounting"

    def ready(self):
        super().ready()
        from omni.events import bus

        from . import services as s

        bus.subscribe("stock.moved", s.on_moved)
