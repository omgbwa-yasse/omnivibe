from omni.sector import module_urls

from . import services as s
from .models import Report

urlpatterns = module_urls("omni_accounting_ifrs_ledger", "accounting_ifrs_ledger", [(Report, "compute", s.compute)])
