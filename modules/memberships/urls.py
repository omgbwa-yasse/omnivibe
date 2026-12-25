from omni.sector import module_urls

from . import services as s
from .models import Member

urlpatterns = module_urls("omni_memberships", "memberships", [(Member, "pay-dues", s.pay_dues)])
