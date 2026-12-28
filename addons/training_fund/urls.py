from omni.sector import module_urls

from . import services as s
from .models import Funding

urlpatterns = module_urls("omni_training_fund", "training_fund", [
    (Funding, "submit", s.submit), (Funding, "approve", s.approve), (Funding, "receive", s.receive),
    (Funding, "refuse", s.refuse)])
