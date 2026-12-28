from omni.sector import module_urls

from . import services as s
from .models import Declaration, Withholding

urlpatterns = module_urls("omni_tax_withholding", "tax_withholding", [
    (Withholding, "withhold", s.withhold), (Withholding, "cancel", s.cancel),
    (Declaration, "gather", s.gather), (Declaration, "file", s.file), (Declaration, "pay", s.pay)])
