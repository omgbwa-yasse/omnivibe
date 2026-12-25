from omni.sector import module_urls

from . import services as s
from .models import Registration, TrainingSession

urlpatterns = module_urls("omni_training_center", "training_center", [
    (TrainingSession, "start", s.start), (TrainingSession, "attendance", s.record_attendance),
    (TrainingSession, "close", s.close), (Registration, "cancel", s.cancel_registration),
])
