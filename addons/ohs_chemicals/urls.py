from omni.sector import module_urls

from . import services as s
from .models import Chemical

urlpatterns = module_urls("omni_ohs_chemicals", "ohs_chemicals", [
    (Chemical, "review_sds", s.review_sds), (Chemical, "withdraw", s.withdraw)])
