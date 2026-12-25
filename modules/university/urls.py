from omni.sector import module_urls

from . import services as s
from .models import AcademicRegistration, ExamSession

urlpatterns = module_urls("omni_university", "university", [
    (AcademicRegistration, "register-units", lambda r, actor=None, unit_ids=(): len(s.register_units(
        r, unit_ids=list(unit_ids), actor=actor))),
    (AcademicRegistration, "transcript", lambda r, actor=None: s.transcript(r)),
    (AcademicRegistration, "award-diploma", s.award_diploma),
    (ExamSession, "marks", s.record_marks), (ExamSession, "deliberate", s.deliberate),
])
