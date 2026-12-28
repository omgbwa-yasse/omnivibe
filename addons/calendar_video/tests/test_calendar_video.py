import pytest

from addons.calendar_video.models import Meeting
from modules.calendar.tests.conftest import hall  # noqa: F401
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_links(hall):  # noqa: F811
    ev = hall.make(title="Conseil municipal")
    m = Meeting.objects.create(event=ev)
    assert m.url.startswith("https://meet.jit.si/conseil-municipal-")
    ev.refresh_from_db()
    assert ev.description.count("Visioconférence : ") == 1
    m.provider, m.url = "teams", "https://evil.example.com/x"
    with pytest.raises(RuleError):
        m.save()
    m.url = "https://teams.microsoft.com/l/meetup-join/abc"
    m.save()
    ev.refresh_from_db()
    assert ev.description.count("Visioconférence : ") == 1 and "teams.microsoft.com" in ev.description
