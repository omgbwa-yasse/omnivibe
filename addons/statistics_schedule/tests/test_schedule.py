"""Add-on statistics_schedule: schedule, rights, sending with attachment."""

import datetime as dt

import pytest
from django.core import mail
from django.core.exceptions import ValidationError
from django.utils import timezone

from addons.statistics_schedule import services as s
from addons.statistics_schedule.models import Schedule
from modules.helpdesk.tests.conftest import office  # noqa: F401
from omni.core.permissions import PermissionDenied

pytestmark = pytest.mark.django_db


def test_schedule_and_send(office):  # noqa: F811
    office.ticket()
    data = {
        "name": "Tickets par statut",
        "module": "helpdesk",
        "resource": "ticket",
        "params": {"group": "status"},
        "fmt": "csv",
        "frequency": "weekly",
        "hour": 7,
        "recipients": "dg@exemple.cm; dg@exemple.cm, x",
    }
    with pytest.raises(PermissionDenied):
        s.save(user=office.outsider, entity_id=office.ent.pk, **data)
    with pytest.raises(ValidationError):
        s.save(user=office.manager, entity_id=office.ent.pk, **{**data, "recipients": "personne"})
    x = s.save(user=office.manager, entity_id=office.ent.pk, **data)
    assert x.recipients == "dg@exemple.cm" and timezone.localtime(x.next_run_at).weekday() == 0
    Schedule.objects.update(next_run_at=timezone.now() - dt.timedelta(minutes=1))
    assert s.run_due() == 1
    x.refresh_from_db()
    assert x.last_error == "" and x.next_run_at > timezone.now()
    att = mail.outbox[0].attachments[0]
    assert att[0].endswith(".csv") and b"Groupe" in (att[1] if isinstance(att[1], bytes) else att[1].encode())
