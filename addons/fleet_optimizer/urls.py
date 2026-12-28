from omni.sector import module_urls

from . import services as s
from .models import Plan

urlpatterns = module_urls("omni_fleet_optimizer", "fleet_optimizer", [(Plan, "optimize", s.optimize)])
