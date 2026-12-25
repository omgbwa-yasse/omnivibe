from omni.sector import module_urls

from . import services as s
from .models import Inventory

urlpatterns = module_urls("omni_stock", "stock", [
    (Inventory, "validate", s.validate_inventory),
])
