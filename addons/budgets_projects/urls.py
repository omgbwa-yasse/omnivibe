from omni.sector import module_urls

from . import services as s
from .models import ProjectBudget

urlpatterns = module_urls("omni_budgets_projects", "budgets_projects", [(ProjectBudget, "refresh", s.refresh)])
