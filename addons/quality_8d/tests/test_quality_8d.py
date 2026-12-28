import datetime as dt

import pytest

from addons.quality_8d import services as s
from addons.quality_8d.models import Report
from modules.quality.services.actions import complete_action, create_action, start_action
from modules.quality.services.nonconformities import start_analysis
from modules.quality.tests.conftest import co  # noqa: F401
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_8d_runs_on_native_nc_and_actions(co):  # noqa: F811
    nc = co.nc()
    start_analysis(actor=co.manager, nc=nc)
    r = Report.objects.create(entity=co.ent, nonconformity=nc, leader=co.manager)
    assert r.number.startswith("8D-")
    with pytest.raises(RuleError, match="team"):
        s.advance(r, actor=co.manager)
    r.team.add(co.alice)
    s.advance(r, actor=co.manager)
    with pytest.raises(RuleError):
        s.advance(r, actor=co.bob)                        # RG04
    r.d2_what = "Bouchons mal sertis, ligne 2, 4 % des bouteilles"
    s.advance(r, actor=co.manager)
    r.d3_containment = "Tri à 100 % du stock"
    s.advance(r, actor=co.manager)
    r.d4_root_cause, r.d4_escape_point = "Molette usée", "Pas de contrôle couple"
    s.advance(r, actor=co.manager)
    nc.refresh_from_db()
    assert nc.root_cause == "Molette usée" and nc.correction == "Tri à 100 % du stock"
    with pytest.raises(RuleError, match="corrective"):
        s.advance(r, actor=co.manager)
    a = create_action(actor=co.manager, entity_id=co.ent.id, title="Changer la molette", owner_id=co.manager.id,
                      nonconformity=nc, due_on=dt.date.today() + dt.timedelta(days=10))
    s.advance(r, actor=co.manager)
    with pytest.raises(RuleError, match="done"):
        s.advance(r, actor=co.manager)
    start_action(actor=co.manager, action=a)
    complete_action(actor=co.manager, action=a, result="Molette changée")
    s.advance(r, actor=co.manager)
    r.d7_prevention, r.d8_lessons = "Plan de maintenance des sertisseuses", "Merci à l'équipe"
    s.advance(r, actor=co.manager)
    s.advance(r, actor=co.manager)
    assert r.step == "done" and r.closed_at
