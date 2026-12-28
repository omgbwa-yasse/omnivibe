from omni.sector import module_urls

from . import services as s
from .models import Expenditure

urlpatterns = module_urls("omni_budgets_public_sector", "budgets_public_sector", [
    (Expenditure, "visa", s.visa), (Expenditure, "liquidate", s.liquidate), (Expenditure, "order", s.order),
    (Expenditure, "pay", s.pay), (Expenditure, "reject", s.reject)])
