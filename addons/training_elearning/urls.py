from omni.sector import module_urls

from . import services as s
from .models import Link

urlpatterns = module_urls("omni_training_elearning", "training_elearning", [(Link, "enroll_all", s.enroll_all)])
