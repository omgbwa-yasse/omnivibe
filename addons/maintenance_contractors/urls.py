from omni.sector import module_urls

from . import services as s
from .models import Assignment

urlpatterns = module_urls("omni_maintenance_contractors", "maintenance_contractors", [
    (Assignment, "quote", s.quote), (Assignment, "order", s.order), (Assignment, "arrived", s.arrived),
    (Assignment, "done", s.done), (Assignment, "cancel", s.cancel)])
