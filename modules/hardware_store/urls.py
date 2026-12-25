from omni.sector import module_urls

from . import services as s
from .models import CreditAccount

urlpatterns = module_urls("omni_hardware_store", "hardware_store", [
    (CreditAccount, "repay", lambda a, actor=None, amount=0, method="cash": s.repay(
        customer=a.customer, amount=amount, method=method, actor=actor)),
])
