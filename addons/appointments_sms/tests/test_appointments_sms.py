"""Add-on appointments_sms: RG01–RG04."""
import datetime as dt

import pytest
from django.utils import timezone

from addons.appointments_sms import services as s
from addons.appointments_sms.models import AppointmentMessage as M
from modules.appointments import services as appt
from modules.appointments.models import Availability, BookableService, Provider
from modules.contacts.models import Contact
from omni.core import settings as st
from omni.sector_testing import shop_world
from omni.testing import UserFactory
from omni.vertical_testing import client

pytestmark = pytest.mark.django_db


@pytest.fixture
def w():
    w = shop_world()
    w.svc = BookableService.objects.create(entity=w.entity, name="Coupe", duration_minutes=60)
    w.pr = Provider.objects.create(entity=w.entity, name="Awa")
    w.pr.services.add(w.svc)
    w.day = timezone.localdate() + dt.timedelta(days=3)
    Availability.objects.create(entity=w.entity, provider=w.pr, weekday=w.day.weekday(), start=dt.time(8),
                                end=dt.time(18))
    w.at = timezone.make_aware(dt.datetime.combine(w.day, dt.time(10)))
    return w


def book(w, phone="699001122", hour=10):
    ct = Contact.objects.create(entity=w.entity, name="Mme Ngo", phone=phone)
    return appt.book(provider=w.pr, service=w.svc, contact=ct, start=w.at.replace(hour=hour))


def test_rg01_rg03_confirmation_then_cancellation(w, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        a = book(w)
    m = M.objects.get(appointment=a, kind="confirmation")
    assert m.state == "sent" and "Coupe" in m.body and w.day.strftime("%d/%m/%Y") in m.body
    with django_capture_on_commit_callbacks(execute=True):
        appt.cancel(a, reason="empêchement")
    assert M.objects.get(appointment=a, kind="cancellation").state == "sent"


def test_rg02_reminder_once_when_due(w, django_capture_on_commit_callbacks):
    st.set_setting("appointments_sms", "send_confirmation", False, actor=UserFactory(is_superuser=True),
                   target_id=w.entity.pk)
    with django_capture_on_commit_callbacks(execute=True):
        a = book(w)
    assert not M.objects.filter(appointment=a).exists()
    assert s.due_reminders(now=a.start - dt.timedelta(hours=30)) == 0      # too early (P02 = 24 h)
    assert s.due_reminders(now=a.start - dt.timedelta(hours=20)) == 1
    assert s.due_reminders(now=a.start - dt.timedelta(hours=19)) == 0      # RG04: once
    m = M.objects.get(appointment=a, kind="reminder")
    assert m.body.startswith("Rappel : Coupe le") and "Awa" in m.body


def test_rg04_no_phone_and_api(w, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        a = book(w, phone="")
    assert M.objects.get(appointment=a).state == "no_phone"
    with django_capture_on_commit_callbacks(execute=True):
        appt.cancel(a)
    assert not M.objects.filter(appointment=a, kind="cancellation").exists()   # nothing was sent before
    root = UserFactory(is_superuser=True)
    data = client(root).get(f"/api/v1/appointments_sms/messages?entity={w.entity.pk}").json()
    assert data["failed"] == 1 and data["items"][0]["state"] == "no_phone"


def test_render_keeps_unknown_variables(w):
    a = book(w)
    assert s.render("{name} {oops}", a) == "Mme Ngo {oops}"
