from omni.apps import OmniModuleConfig


class BudgetsPurchasesConfig(OmniModuleConfig):
    default = True
    name = "addons.budgets_purchases"
    label = "omni_budgets_purchases"
    verbose_name = "Purchase orders commit the budget"

    def ready(self):
        super().ready()
        from django.db.models.signals import pre_save

        from modules.purchases.models import PurchaseOrder

        from . import services

        pre_save.connect(services.on_order_save, sender=PurchaseOrder, dispatch_uid="budgets_purchases")
