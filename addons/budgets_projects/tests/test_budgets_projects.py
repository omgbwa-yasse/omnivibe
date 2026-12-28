"""budgets_projects: actual from analytic lines, alert then overrun."""
import datetime as dt
from decimal import Decimal

import pytest

from addons.budgets_projects import services as s
from addons.budgets_projects.models import ProjectBudget
from modules.analytic.models import AnalyticLine
from modules.analytic.tests.conftest import a, post_rent  # noqa: F401
from modules.projects.models import Project
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_envelope(a, django_capture_on_commit_callbacks):  # noqa: F811
    p = Project.objects.create(entity=a.entity, code="P1", name="Pont", manager=a.boss, start_date=dt.date(2026, 1, 1),
                               end_date=dt.date(2026, 12, 31))
    with pytest.raises(RuleError):
        ProjectBudget.objects.create(entity=a.entity, project=p, section=a.tech, nature="Matériel", planned=0)
    pb = ProjectBudget.objects.create(entity=a.entity, project=p, section=a.tech, nature="Matériel", planned=1000)
    entry = post_rent(a.entity, amount="950", account="605")
    AnalyticLine.objects.filter(entry_id=entry.pk).delete()
    AnalyticLine.objects.create(entity=a.entity, entry_id=entry.pk, journal_line_id=entry.lines.get(account__code="605").pk, axis=a.axis, section=a.tech, date=dt.date(2026, 3, 1),
                                amount=950, account_code="605", source="manual")
    with django_capture_on_commit_callbacks(execute=True):
        s.refresh(pb)
    assert pb.actual == Decimal(950) and pb.rate == Decimal("95.0")
