import datetime as dt

import pytest
from django.utils import timezone

from modules.elearning import services as s
from modules.elearning.models import Assignment, Choice, Course, Lesson, Question, Quiz
from omni.sector import RuleError
from omni.sector_testing import shop_world

pytestmark = pytest.mark.django_db


def test_course_flow():
    w = shop_world()
    c = Course.objects.create(entity=w.entity, code="py", title="Python")
    with pytest.raises(RuleError):
        s.publish(c)
    l1 = Lesson.objects.create(entity=w.entity, course=c, title="Intro")
    s.publish(c)
    q = Quiz.objects.create(entity=w.entity, course=c, title="Quiz", max_attempts=2)
    qu = Question.objects.create(entity=w.entity, quiz=q, text="2+2", points=2, multiple=True)
    ok1 = Choice.objects.create(entity=w.entity, question=qu, text="4", is_correct=True)
    ok2 = Choice.objects.create(entity=w.entity, question=qu, text="IV", is_correct=True)
    e = s.enroll(course=c, learner=w.contact())
    with pytest.raises(RuleError):
        s.enroll(course=c, learner=e.learner)
    assert s.submit_quiz(e, quiz_id=q.pk, answers={str(qu.pk): [ok1.pk]}).percent == 0     # RG03 partial = 0
    s.complete_lesson(e, lesson_id=l1.pk)
    assert e.progress == 100 and e.completed_at is None
    s.submit_quiz(e, quiz_id=q.pk, answers={str(qu.pk): [ok1.pk, ok2.pk]})
    e.refresh_from_db()
    assert e.completed_at is not None
    with pytest.raises(RuleError):
        s.submit_quiz(e, quiz_id=q.pk, answers={})
    a = Assignment.objects.create(entity=w.entity, course=c, title="TP", accept_late=False,
                                  due_at=timezone.now() - dt.timedelta(days=1))
    with pytest.raises(RuleError):
        s.submit_assignment(e, assignment_id=a.pk, content="x")
