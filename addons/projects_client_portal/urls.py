from omni.sector import module_urls

from . import services as s
from .models import Deliverable

urlpatterns = module_urls("omni_projects_client_portal", "projects_client_portal", [(Deliverable, "submit", s.submit)])
