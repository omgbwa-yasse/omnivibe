import datetime as dt
from decimal import Decimal

import pytest

from modules.school import services as s
from modules.school.models import Assessment, ClassSubject, FeeItem, Level, SchoolClass, SchoolYear, Subject, Term
from omni.sector import RuleError
from omni.sector_testing import shop_world

pytestmark = pytest.mark.django_db


@pytest.fixture
def sch():
    w = shop_world()
    e = w.entity
    w.year = SchoolYear.objects.create(entity=e, name="2026-2027", start_date=dt.date(2026, 9, 1),
                                       end_date=dt.date(2027, 6, 30))
    w.cm2 = Level.objects.create(entity=e, code="cm2", name="CM2")
    w.cls = SchoolClass.objects.create(entity=e, year=w.year, level=w.cm2, name="CM2 A", capacity=2)
    w.math = ClassSubject.objects.create(entity=e, school_class=w.cls, coefficient=3,
                                         subject=Subject.objects.create(entity=e, code="math", name="Maths"))
    w.fr = ClassSubject.objects.create(entity=e, school_class=w.cls, coefficient=1,
                                       subject=Subject.objects.create(entity=e, code="fr", name="Français"))
    w.t1 = Term.objects.create(entity=e, year=w.year, name="T1", start_date=dt.date(2026, 9, 1),
                               end_date=dt.date(2026, 12, 15))
    w.parent = w.contact("Parent")
    w.st = [s.register_student(entity=e, contact=w.contact(f"Élève {i}"), guardian=w.parent) for i in range(3)]
    return w


def test_rg01_rg02_enrolment(sch):
    e1 = s.enroll(student=sch.st[0], school_class=sch.cls)
    assert sch.st[0].registration_number.startswith("EL-TST-")
    with pytest.raises(RuleError):
        s.enroll(student=sch.st[0], school_class=sch.cls)
    s.enroll(student=sch.st[1], school_class=sch.cls)
    with pytest.raises(RuleError):
        s.enroll(student=sch.st[2], school_class=sch.cls)
    assert e1.state == "active"


def test_rg03_rg04_report_cards_and_rank(sch):
    a, b = (s.enroll(student=st, school_class=sch.cls) for st in sch.st[:2])
    m = Assessment.objects.create(entity=sch.entity, class_subject=sch.math, term=sch.t1, name="DS1",
                                  date=dt.date(2026, 10, 1))
    f = Assessment.objects.create(entity=sch.entity, class_subject=sch.fr, term=sch.t1, name="Dictée",
                                  date=dt.date(2026, 10, 2), max_score=10)
    with pytest.raises(RuleError):
        s.record_grades(m, scores={a.pk: 25})
    s.record_grades(m, scores={a.pk: 16, b.pk: 8})
    s.record_grades(f, scores={a.pk: 5, b.pk: 10})
    cards = {c.enrollment_id: c for c in s.compute_report_cards(sch.cls, term=sch.t1, publish=True)}
    # a: (16×3 + 10×1)/4 = 14.50 ; b: (8×3 + 20×1)/4 = 11.00
    assert cards[a.pk].average == Decimal("14.50") and cards[a.pk].rank == 1
    assert cards[b.pk].average == Decimal("11.00") and cards[b.pk].rank == 2
    assert s.decide_year_end(sch.cls) == {"promoted": 2, "repeat": 0}


def test_rg05_fees_billed_once_to_guardian(sch):
    e1 = s.enroll(student=sch.st[0], school_class=sch.cls)
    FeeItem.objects.create(entity=sch.entity, year=sch.year, level=sch.cm2, label="Scolarité T1", amount=75000,
                           due_date=dt.date(2026, 10, 1))
    FeeItem.objects.create(entity=sch.entity, year=sch.year, label="APE", amount=10000, due_date=dt.date(2026, 9, 30))
    assert len(s.bill_fees(e1)) == 2 and s.bill_fees(e1) == []
    assert s.fees_balance(e1) == Decimal("85000.00")
    assert e1.fee_invoices.first().invoice.customer == sch.parent


def test_dashboard_indicators_and_rights(sch):
    """Generic sector dashboard (/<module>/_dashboard): KPIs of dashboard.py, counts per state, rights."""
    from rest_framework.test import APIClient

    from omni.sector import sector_dashboard
    from omni.testing import PositionFactory, UnitFactory, holder

    s.enroll(student=sch.st[0], school_class=sch.cls)
    d = sector_dashboard("school", sch.entity.id)
    kpis = {k["key"]: k["value"] for k in d["kpis"]}
    assert kpis["students"] == "1" and kpis["classes"] == "1"
    assert any(st["slug"] == "enrollments" and st["counts"][0]["count"] == 1 for st in d["states"])
    viewer = holder(PositionFactory(unit=UnitFactory(entity=sch.entity)), "school.view")
    from rest_framework.authtoken.models import Token

    def get(user):
        api = APIClient()
        api.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.get_or_create(user=user)[0].key}")
        return api.get(f"/api/v1/school/_dashboard?entity={sch.entity.id}").status_code

    assert get(viewer) == 200
    assert get(sch.user) == 403
