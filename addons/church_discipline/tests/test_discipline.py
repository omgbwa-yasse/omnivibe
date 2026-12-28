import datetime as dt

import pytest
from django.utils import timezone

from addons.church_discipline import services as s
from addons.church_discipline.models import Case, Hearing, Measure, RestorationStep
from addons.church_discipline.workflows import case_flow
from modules.church.models import Member
from omni.testing import contact
from omni.vertical_testing import assert_contract, world


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("church_discipline", extra=("church",))
    w.today = timezone.localdate()
    m = Member.objects.create(entity=w.a, contact=contact(w.a, "Personne Concernée", kind="person"))
    w.case = Case(entity=w.a, member=m, reported_on=w.today, facts="Faits confidentiels")
    s.validate_case(w.case)
    w.case.save()
    return w


def test_contract(w):
    assert_contract("church_discipline")


def test_hearing_before_decision_end_of_measure_and_restoration(w):
    case = case_flow.run(w.case, "hear", actor=w.manager)
    susp = Measure.objects.get(entity=w.a, code="suspension-ministere")
    with pytest.raises(Exception, match="RG03"):
        case_flow.run(case, "decide", actor=w.manager, data={"measure_id": susp.pk, "decision": "x"})
    h = Hearing(entity=w.a, case=case, date=w.today, attendees="Comité", notes="Entendu")
    s.validate_hearing(h)
    h.save()
    with pytest.raises(Exception, match="RG04"):
        case_flow.run(case, "decide", actor=w.manager, data={"measure_id": susp.pk, "decision": "Suspension"})
    end = (w.today + dt.timedelta(days=90)).isoformat()
    case = case_flow.run(case, "decide", actor=w.manager,
                         data={"measure_id": susp.pk, "decision": "Suspension de 3 mois", "measure_end": end})
    assert case.number.startswith("DISC-") and case.measure_end
    case = case_flow.run(case, "restore", actor=w.manager)
    step = RestorationStep.objects.create(entity=w.a, case=case, action="Accompagnement", due_on=w.today)
    with pytest.raises(Exception, match="RG05"):
        case_flow.run(case, "close", actor=w.manager, data={"reason": "Fin"})
    RestorationStep.objects.filter(pk=step.pk).update(done_on=w.today)
    assert case_flow.run(case, "close", actor=w.manager, data={"reason": "Restauré"}).status == "closed"
