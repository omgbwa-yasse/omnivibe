"""Liaison school → portal: the parent sees each child's report cards, grades, absences and school fees."""
import datetime as dt

import pytest

from addons.portal import services as portal
from modules.school import services as s
from modules.school.models import Assessment, AttendanceEntry, FeeItem
from modules.school.tests.test_services import sch  # noqa: F401 — fixture

pytestmark = pytest.mark.django_db


def test_parent_sees_cards_grades_absences_and_fees(sch):  # noqa: F811
    a, b = (s.enroll(student=st, school_class=sch.cls) for st in sch.st[:2])
    m = Assessment.objects.create(entity=sch.entity, class_subject=sch.math, term=sch.t1, name="DS1",
                                  date=dt.date(2026, 10, 1))
    s.record_grades(m, scores={a.pk: 16, b.pk: 8})
    s.compute_report_cards(sch.cls, term=sch.t1, publish=True)
    AttendanceEntry.objects.create(entity=sch.entity, enrollment=a, date=dt.date(2026, 10, 5), hours=2)
    FeeItem.objects.create(entity=sch.entity, year=sch.year, label="Scolarité T1", amount=75000,
                           due_date=dt.date(2026, 10, 1))
    s.bill_fees(a)
    data = portal.overview(sch.parent)
    school = [x for x in data["sections"] if x["kind"] == "omni_school.enrollment"]
    assert len(school) == 2 and "CM2 A" in school[0]["title"]
    first = next(x for x in school if sch.st[0].contact.name in x["title"])
    titles = [r["title"] for r in first["rows"]]
    assert any(t.startswith("Bulletin T1 : 16/20 · rang 1/2") for t in titles)
    assert any("Maths — DS1 : 16/20" in t for t in titles)
    assert any(r["status"] == "Absence" for r in first["rows"]) and "2 h d'absence" in first["title"]
    assert all(x["kind"] != "omni_school.student" for x in data["sections"])        # replaced by the section
    fees = [r for x in data["sections"] if x["kind"] == "omni_sales.salesdocument" for r in x["rows"]]
    assert fees and fees[0]["pay"] and fees[0]["due"] == "75000.00"


def test_unpublished_card_and_other_parent(sch):  # noqa: F811
    a = s.enroll(student=sch.st[0], school_class=sch.cls)
    s.compute_report_cards(sch.cls, term=sch.t1, publish=False)
    rows = [r for x in portal.overview(sch.parent)["sections"] if x["kind"] == "omni_school.enrollment"
            for r in x["rows"]]
    assert not any(r["status"] == "Bulletin" for r in rows)
    assert portal.overview(sch.contact("Autre parent"))["sections"] == []
    assert a
