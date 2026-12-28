from omni.sector import module_urls

from . import services as s
from .models import Review

urlpatterns = module_urls("omni_training_reviews", "training_reviews", [
    (Review, "answer", s.answer), (Review, "manager", s.manager)])
