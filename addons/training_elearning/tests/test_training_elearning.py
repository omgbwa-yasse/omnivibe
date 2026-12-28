"""training_elearning: enroll the session on the course, completion credits the enrollment."""
import pytest

from addons.training_elearning import services as s
from addons.training_elearning.models import Learner, Link
from modules.attendance.tests.conftest import company  # noqa: F401
from modules.elearning import services as el
from modules.elearning.models import Course, Lesson
from modules.training.services import sessions
from modules.training.tests.conftest import trn  # noqa: F401
from modules.training.tests.test_training import new_session
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_link_and_completion(trn, django_capture_on_commit_callbacks):  # noqa: F811
    se = new_session(trn, days=1)
    a, _ = sessions.enroll(actor=trn.trn_officer, session=se, employee=trn.alice)
    c = Course.objects.create(entity=trn.hq, code="xl", title="Excel en ligne")
    link = Link.objects.create(entity=trn.hq, session=se, course=c, hours=7)
    with pytest.raises(RuleError):
        s.enroll_all(link)
    lesson = Lesson.objects.create(entity=trn.hq, course=c, title="Intro")
    el.publish(c)
    s.enroll_all(link)
    s.enroll_all(link)
    learner = Learner.objects.get(link=link)
    assert Learner.objects.count() == 1
    with django_capture_on_commit_callbacks(execute=True):
        el.complete_lesson(learner.course_enrollment, lesson_id=lesson.pk)
    learner.refresh_from_db()
    a.refresh_from_db()
    assert learner.completed_at and a.attendance_rate == 100
