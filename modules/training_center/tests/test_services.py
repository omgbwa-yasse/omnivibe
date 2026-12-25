import datetime as dt

import pytest

from modules.training_center import services as s
from modules.training_center.models import TrainingProgram, TrainingSession
from omni.sector import RuleError
from omni.sector_testing import shop_world

pytestmark = pytest.mark.django_db


def test_waiting_list_attendance_certificates():
    w = shop_world()
    p = TrainingProgram.objects.create(entity=w.entity, code="sst", title="Secourisme", price=50000,
                                       duration_hours=14)
    ses = TrainingSession.objects.create(entity=w.entity, program=p, capacity=2, min_participants=2,
                                         start_date=dt.date(2026, 3, 2), end_date=dt.date(2026, 3, 3))
    r1, r2, r3 = (s.register(session=ses, trainee=w.contact(f"S{i}")) for i in range(3))
    assert (r1.state, r3.state) == ("confirmed", "waiting") and r1.invoice.total == 50000
    s.cancel_registration(r2)
    r3.refresh_from_db()
    assert r3.state == "confirmed"
    s.start(ses)
    with pytest.raises(RuleError):
        s.record_attendance(ses, date="2026-03-10", present_ids=[])
    s.record_attendance(ses, date="2026-03-02", present_ids=[r1.pk, r3.pk])
    s.record_attendance(ses, date="2026-03-03", present_ids=[r1.pk])
    assert s.close(ses) == {"certified": 1, "not_certified": 1}
    r1.refresh_from_db()
    assert r1.certificate.number.startswith("ATT-TST-")
