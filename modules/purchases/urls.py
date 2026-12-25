from omni.sector import module_urls

from . import services as s
from .models import PurchaseOrder

urlpatterns = module_urls("omni_purchases", "purchases", [
    (PurchaseOrder, "confirm", s.confirm_order),
    (PurchaseOrder, "receive", s.receive),
    (PurchaseOrder, "cancel", s.cancel_order),
])
