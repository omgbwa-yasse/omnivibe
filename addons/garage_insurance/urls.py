from omni.sector import module_urls

from . import services as s
from .models import Claim

urlpatterns = module_urls("omni_garage_insurance", "garage_insurance", [
    (Claim, "assess", s.assess), (Claim, "agree", s.agree), (Claim, "refuse", s.refuse),
    (Claim, "settle", s.settle), (Claim, "cancel", s.cancel)])
