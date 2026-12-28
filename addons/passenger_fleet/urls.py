from omni.sector import module_urls

from . import services as s
from .models import Link

urlpatterns = module_urls("omni_passenger_fleet", "passenger_fleet", [(Link, "link_all", s.link_all_action)])
