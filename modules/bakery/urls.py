from omni.sector import module_urls

from . import services as s
from .models import ProductionOrder

urlpatterns = module_urls("omni_bakery", "bakery", [(ProductionOrder, "produce", s.produce)])
