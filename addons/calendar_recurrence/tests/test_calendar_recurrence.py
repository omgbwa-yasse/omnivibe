import pytest

from addons.calendar_recurrence import services as s
from addons.calendar_recurrence.models import Occurrence, Series
from modules.calendar.tests.conftest import at, hall  # noqa: F401
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_weekly_series(hall):  # noqa: F811
    first = hall.make(title="Point hebdo", start=at(1, 9))
    with pytest.raises(RuleError):
        Series.objects.create(event=first, rrule="FREQ=SOMETIMES")
    skip = at(15, 9).date().isoformat()
    ser = Series.objects.create(event=first, rrule="FREQ=WEEKLY;COUNT=5", exdates=[skip])
    s.generate(ser)
    occ = list(Occurrence.objects.filter(series=ser))
    assert len(occ) == 3 and all(o.event and o.event.title == "Point hebdo" for o in occ)   # 4 after first − 1 excluded
    s.generate(ser)
    assert Occurrence.objects.filter(series=ser).count() == 3                              # idempotent
    s.end_series(ser, now=at(10, 0))
    assert sorted(o.event.status for o in Occurrence.objects.filter(series=ser)) == ["cancelled", "cancelled",
                                                                                     "confirmed"]
