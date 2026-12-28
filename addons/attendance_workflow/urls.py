from omni.sector import module_urls

from . import services as s
from .models import Approval

urlpatterns = module_urls("omni_attendance_workflow", "attendance_workflow",
                          [(Approval, "approve", s.approve), (Approval, "refuse", s.refuse)])
