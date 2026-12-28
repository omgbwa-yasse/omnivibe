from omni.sector import module_urls

from . import services as s
from .models import Statement

urlpatterns = module_urls("omni_billing_partners", "billing_partners",
                          [(Statement, "gather", s.gather), (Statement, "pay", s.pay)])
