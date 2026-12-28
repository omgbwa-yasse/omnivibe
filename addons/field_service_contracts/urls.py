from omni.sector import module_urls

from . import services as s
from .models import Coverage

urlpatterns = module_urls("omni_field_service_contracts", "field_service_contracts",
                          [(Coverage, "recompute", s.recompute)])
