"""training_reviews: created at close, opened when due, employee then manager."""
import datetime as dt

import pytest

from addons.training_reviews import services as s
from addons.training_reviews.models import Review
from modules.attendance.tests.conftest import company  # noqa: F401
from modules.training.services import sessions
from modules.training.tests.conftest import trn  # noqa: F401
from modules.training.tests.test_training import attend, new_session
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_cold_review(trn, django_capture_on_commit_callbacks):  # noqa: F811
    se = new_session(trn, days=1)
    a, _ = sessions.enroll(actor=trn.trn_officer, session=se, employee=trn.alice)
    attend(trn, se, a, 2)
    with django_capture_on_commit_callbacks(execute=True):
        sessions.close_session(actor=trn.trn_officer, session=se)
    r = Review.objects.get(enrollment=a)
    assert r.due_on == se.ends_on + dt.timedelta(days=90)
    with pytest.raises(RuleError):
        s.answer(r, applied=4, useful=5)
    assert s.open_due(r.due_on) == 1
    r.refresh_from_db()
    with pytest.raises(RuleError):
        s.answer(r, applied=7, useful=5)
    s.answer(r, applied=4, useful=5, comment="Utilisé chaque semaine")
    s.manager(r, score=4)
    assert r.state == "done"
