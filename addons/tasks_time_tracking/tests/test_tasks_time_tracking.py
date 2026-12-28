import datetime as dt

import pytest
from django.utils import timezone

from addons.tasks_time_tracking import services as s
from addons.tasks_time_tracking.models import Entry
from modules.tasks.tests.conftest import office  # noqa: F401
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_timer_and_entries(office):  # noqa: F811
    t1, t2 = office.make(), office.make(title="Autre")
    e1 = s.start(t1, office.chief)
    e2 = s.start(t2, office.chief)
    e1.refresh_from_db()
    assert e1.ended_at and not e2.ended_at                       # one running stopwatch
    now = timezone.localtime().replace(hour=8, minute=0, second=0, microsecond=0)
    Entry.objects.create(task=t1, user=office.chief, started_at=now, ended_at=now + dt.timedelta(minutes=90))
    assert s.total(t1) >= 90
    with pytest.raises(RuleError):
        Entry.objects.create(task=t1, user=office.chief, started_at=now, ended_at=now + dt.timedelta(hours=13))
    s.on_task_closed("task.completed", {"task_id": str(t2.pk)})
    e2.refresh_from_db()
    assert e2.ended_at
