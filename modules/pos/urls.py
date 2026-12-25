from omni.sector import module_urls

from . import services as s
from .models import PosRegister, PosSession

urlpatterns = module_urls("omni_pos", "pos", [
    (PosRegister, "open", s.open_session),
    (PosSession, "close", s.close_session),
    (PosSession, "report", lambda obj, actor=None: s.session_report(obj)),
])
