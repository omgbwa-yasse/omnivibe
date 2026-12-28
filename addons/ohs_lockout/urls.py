from omni.sector import module_urls

from . import services as s
from .models import Lock, Lockout

urlpatterns = module_urls("omni_ohs_lockout", "ohs_lockout", [
    (Lockout, "isolate", s.isolate), (Lockout, "verify", s.verify), (Lockout, "release", s.release),
    (Lock, "remove", s.remove)])
