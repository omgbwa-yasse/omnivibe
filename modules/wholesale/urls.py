from omni.sector import module_urls

from . import services as s
from .models import CustomerReturn, Tour

urlpatterns = module_urls("omni_wholesale", "wholesale", [
    (Tour, "close", s.close_tour), (CustomerReturn, "process", s.process_return),
])
