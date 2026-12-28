from omni.sector import module_urls

from . import services as s
from .models import Run

urlpatterns = module_urls("omni_accounting_consolidation", "accounting_consolidation", [(Run, "compute", s.compute)])
