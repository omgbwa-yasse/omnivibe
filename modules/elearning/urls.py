from omni.sector import module_urls

from . import services as s
from .models import Course, CourseEnrollment, Submission

urlpatterns = module_urls("omni_elearning", "elearning", [
    (Course, "publish", s.publish),
    (Course, "report", lambda c, actor=None: s.course_report(c)),
    (CourseEnrollment, "complete-lesson", s.complete_lesson),
    (CourseEnrollment, "submit-quiz", lambda e, actor=None, **kw: s.submit_quiz(e, actor=actor, **kw)),
    (CourseEnrollment, "submit-assignment", s.submit_assignment),
    (Submission, "grade", s.grade_submission),
])
