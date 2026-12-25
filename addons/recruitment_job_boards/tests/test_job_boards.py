"""Careers page, Indeed feed, online application (consent, CV, source, duplicates, deadline), rights."""
# ruff: noqa: F811
from __future__ import annotations

import datetime as dt
import xml.etree.ElementTree as ET

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client

from addons.recruitment_job_boards import services as s
from addons.recruitment_job_boards.models import JobBoard
from modules.attendance.tests.conftest import company  # noqa: F401
from modules.recruitment.models import Application, Candidate, CandidateDocument, Consent, Opening
from modules.recruitment.tests.conftest import rec  # noqa: F401
from modules.recruitment.tests.test_recruitment import opening_for

pytestmark = pytest.mark.django_db


@pytest.fixture
def t(rec):
    rec.o = opening_for(rec)
    rec.board = JobBoard.objects.create(entity_id=rec.hq.pk, name="Indeed", code="indeed")
    return rec


def form(**kw):
    return {"last_name": "Ekotto", "first_names": "Line", "email": "line@example.cm", "consent": "on", **kw}


def test_careers_page_and_feed_list_public_openings(t):
    assert [j["number"] for j in s.careers(t.hq.pk)["jobs"]] == [t.o.number]
    root = ET.fromstring(s.feed(t.board.token).split("\n", 1)[1])
    job = root.find("job")
    assert job.findtext("referencenumber") == t.o.number and job.findtext("url").endswith(
        f"/careers/{t.hq.pk}/{t.o.number}?source=indeed")
    Opening.objects.filter(pk=t.o.pk).update(internal=True)
    assert s.careers(t.hq.pk)["jobs"] == []
    with pytest.raises(ValidationError):
        s.feed("nope")


def test_application_keeps_consent_cv_and_board(t):
    cv = SimpleUploadedFile("cv.pdf", b"%PDF-1.4 cv", content_type="application/pdf")
    x = s.apply(t.hq.pk, t.o.number, form(source="indeed"), cv)
    a = Application.objects.get(pk=x.application_id)
    assert a.opening == t.o and a.source.code == "INDEED" and a.stage.order == min(
        t.o.stages.values_list("order", flat=True))
    assert Consent.objects.filter(candidate=a.candidate, origin="careers").exists()
    assert CandidateDocument.objects.filter(candidate=a.candidate).count() == 1
    with pytest.raises(ValidationError):                    # second open application on the same opening
        s.apply(t.hq.pk, t.o.number, form(email="LINE@example.cm"))
    assert Candidate.objects.filter(entity=t.hq, email="line@example.cm").count() == 1
    with pytest.raises(ValidationError):
        s.apply(t.hq.pk, t.o.number, form(email="x@example.cm", consent=""))
    with pytest.raises(ValidationError):
        s.apply(t.hq.pk, t.o.number, form(email="y@example.cm"),
                SimpleUploadedFile("cv.exe", b"MZ", content_type="application/octet-stream"))


def test_deadline_closes_the_offer_and_public_api(t):
    c = Client()
    url = f"/api/v1/recruitment_job_boards/public/{t.hq.pk}/{t.o.number}"
    assert c.get(url).json()["job"]["title"] == t.o.title
    r = c.post(url, form(email="z@example.cm", source="indeed"))
    assert r.status_code == 200 and r.json()["ok"]
    Opening.objects.filter(pk=t.o.pk).update(deadline=dt.date(2020, 1, 1))
    assert c.get(url).status_code == 404
    assert c.post(url, form(email="w@example.cm")).status_code == 404


def test_screen_simulation_and_rights(t):
    x = s.simulate(t.rec_admin, t.hq.pk, t.board.pk)
    assert x.channel == "demo" and x.board == t.board
    ov = s.overview(t.recruiter, t.hq.pk)
    assert ov["boards"][0]["applications"] == 1 and ov["boards"][0]["feed"] is None
    with pytest.raises(Exception):  # noqa: B017 - omni PermissionDenied
        s.save_board(t.recruiter, t.hq.pk, {"name": "Emploi.cm"})
