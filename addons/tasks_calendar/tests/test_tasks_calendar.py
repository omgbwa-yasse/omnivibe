"""Add-on tasks_calendar: RG01–RG04."""

import datetime as dt

import pytest
from django.utils import timezone

from addons.tasks_calendar import services as s
from modules.calendar.models import Event
from modules.tasks.services.task import complete_task, update_task
from modules.tasks.tests.conftest import office  # noqa: F401

pytestmark = pytest.mark.django_db


def test_rg01_to_rg04(office, django_capture_on_commit_callbacks):  # noqa: F811
    with django_capture_on_commit_callbacks(execute=True):
        t = office.make(title="Rapport mensuel", due_on=dt.date(2026, 12, 30), assignee_id=office.agent.pk)
    ev = Event.objects.get()
    assert ev.all_day and ev.calendar.owner_user_id == office.agent.pk and ev.title == "Échéance : Rapport mensuel"
    assert ev.visibility == "private" and timezone.localtime(ev.start).date() == dt.date(2026, 12, 30)
    with django_capture_on_commit_callbacks(execute=True):
        update_task(task=t, actor=office.chief, changes={"due_on": dt.date(2027, 1, 5)})
    assert timezone.localtime(Event.objects.get().start).date() == dt.date(2027, 1, 5)
    assert s.sync(office.hall.pk) == 1 and Event.objects.count() == 1
    with django_capture_on_commit_callbacks(execute=True):
        complete_task(task=t, actor=office.chief, system=True)
    assert not Event.objects.exists()
