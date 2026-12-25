import pytest

from modules.school import services as school
from modules.university import services as s
from modules.university.models import ExamSession, Faculty, Program, TeachingUnit
from omni.sector import RuleError
from omni.sector_testing import shop_world

pytestmark = pytest.mark.django_db


def test_lmd_compensation_and_diploma():
    w = shop_world()
    fac = Faculty.objects.create(entity=w.entity, code="fs", name="Sciences")
    prog = Program.objects.create(entity=w.entity, faculty=fac, code="l-info", name="Licence Info", degree="L",
                                  credits_required=12)
    u1 = TeachingUnit.objects.create(entity=w.entity, program=prog, code="INF101", name="Algo", semester=1,
                                     credits=6, continuous_weight=0)
    u2 = TeachingUnit.objects.create(entity=w.entity, program=prog, code="INF102", name="Maths", semester=1,
                                     credits=6, continuous_weight=0)
    big = TeachingUnit.objects.create(entity=w.entity, program=prog, code="X", name="X", semester=1, credits=30)
    st = school.register_student(entity=w.entity, contact=w.contact("Étudiant"))
    reg = s.register(student=st, program=prog, academic_year="2026-2027")
    with pytest.raises(RuleError):
        s.register_units(reg, unit_ids=[u1.pk, u2.pk, big.pk])
    ur1, ur2 = s.register_units(reg, unit_ids=[u1.pk, u2.pk])
    ses = ExamSession.objects.create(entity=w.entity, program=prog, academic_year="2026-2027", semester=1,
                                     start_date="2027-01-10")
    s.record_marks(ses, marks={ur1.pk: 14, ur2.pk: 8})
    assert s.deliberate(ses) == {"validated": 1, "compensated": 1, "failed": 0}
    d = s.award_diploma(reg)
    assert d.credits == 12 and d.mention == "Passable" and d.number
