from omni.apps import OmniModuleConfig


class SalesPricelistsConfig(OmniModuleConfig):
    default = True
    name = "addons.sales_pricelists"
    label = "omni_sales_pricelists"
    verbose_name = "Price lists"

    def ready(self):
        super().ready()
        from django.db.models.signals import pre_save

        from modules.sales.models import SalesLine

        from . import services as s

        pre_save.connect(s.on_line_save, sender=SalesLine, dispatch_uid="sales_pricelists_line")
