from omni.sector import module_urls

from . import services as s
from .models import Key

urlpatterns = module_urls("omni_analytic_allocation_keys", "analytic_allocation_keys",
                          [(Key, "compute", s.compute), (Key, "apply", s.apply)])
