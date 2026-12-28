from omni.sector import module_urls

from . import services as s
from .models import Submission

urlpatterns = module_urls("omni_billing_einvoicing", "billing_einvoicing", [(Submission, "send", s.send)])
