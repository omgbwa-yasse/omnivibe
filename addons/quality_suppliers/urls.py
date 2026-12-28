from omni.sector import module_urls

from . import services as s
from .models import Supplier

urlpatterns = module_urls("omni_quality_suppliers", "quality_suppliers", [
    (Supplier, "approve", s.approve), (Supplier, "block", s.block)])
