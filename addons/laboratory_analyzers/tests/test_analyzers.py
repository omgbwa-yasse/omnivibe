"""Analysers: HL7 and ASTM reading, values through the module rules, unknown samples, validated reports, inbox."""
from __future__ import annotations

from decimal import Decimal

import pytest
from django.test import Client
from django.utils import timezone

from addons.laboratory_analyzers import parsers
from addons.laboratory_analyzers import services as s
from addons.laboratory_analyzers.models import Analyzer
from modules.laboratory import defaults
from modules.laboratory.models import LabRequest, LabResult, LabTest
from omni.core.settings import set_setting
from omni.testing import contact
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db
HL7 = ("MSH|^~\\&|BC5150|LAB|OMNI|LAB|20261224101500||ORU^R01|M1|P|2.5\r"
       "PID|1||P1\rOBR|1|LAB-T-1|LAB-T-1\r"
       "OBX|1|NM|GLU^Glucose||1.45|g/L|0.70-1.10|H|||F\r"
       "OBX|2|ST|GE^Goutte épaisse||Négatif||||||F\r"
       "OBX|3|NM|XYZ^Inconnu||3|||||F\r")
ASTM = ("\x021H|\\^&|||Cobas\r"
        "P|1\r"
        "O|1|LAB-T-1||^^^GLU\r"
        "R|1|^^^GLU|0.95|g/L||N||F\r"
        "L|1|N\r\x0312\r\n")


@pytest.fixture
def w(db):
    w = world("laboratory")
    defaults.install(w.a)
    w.req = LabRequest.objects.create(entity=w.a, number="LAB-T-1", patient=contact(w.a, "Paul", kind="person"),
                                      requested_on=timezone.localdate(), status="collected")
    for code in ("glu", "ge"):
        r = LabResult(entity=w.a, request=w.req, test=LabTest.objects.get(entity=w.a, code=code))
        r.unit, r.price = r.test.unit, r.test.price
        r.save()
    w.an = Analyzer.objects.create(entity_id=w.a.pk, name="BC-5150", code_map={"GLU": "glu", "GE": "ge"})
    return w


def test_parsers_read_hl7_and_framed_astm():
    samples, header = parsers.hl7(HL7)
    assert header["control_id"] == "M1" and samples[0]["sample"] == "LAB-T-1"
    assert [r["code"] for r in samples[0]["results"]] == ["GLU", "GE", "XYZ"]
    samples, _ = parsers.astm(ASTM)
    assert samples == [{"sample": "LAB-T-1", "results": [{"code": "GLU", "value": "0.95", "unit": "g/L",
                                                          "flag": "N"}]}]
    assert "MSA|AA|M1" in parsers.ack(header)
    with pytest.raises(parsers.ParseError):
        parsers.hl7("PID|1")


def test_values_follow_the_module_rules(w):
    m, _ = s.ingest(w.an, HL7)
    glu = LabResult.objects.get(request=w.req, test__code="glu")
    ge = LabResult.objects.get(request=w.req, test__code="ge")
    assert glu.value == Decimal("1.450") and glu.flag in ("H", "C") and glu.updated_by_id is None
    assert ge.text_value == "Négatif"
    assert m.status == "partial" and m.filled == 2 and any("XYZ" in p for p in m.problems)
    m2, _ = s.ingest(w.an, HL7)                       # kept unless P02
    assert m2.filled == 0 and LabResult.objects.get(pk=glu.pk).value == Decimal("1.450")
    set_setting("laboratory_analyzers", "overwrite", True, actor=w.manager, target_id=w.a.pk)
    w.an.protocol = "astm"
    s.ingest(w.an, ASTM)
    assert LabResult.objects.get(pk=glu.pk).value == Decimal("0.950")


def test_unknown_sample_and_validated_report_change_nothing(w):
    m, _ = s.ingest(w.an, HL7.replace("LAB-T-1", "LAB-X"))
    assert m.status == "error" and "LAB-X" in m.problems[0]
    LabRequest.objects.filter(pk=w.req.pk).update(status="validated")
    m, _ = s.ingest(w.an, HL7)
    assert m.filled == 0 and LabResult.objects.get(request=w.req, test__code="glu").value is None


def test_inbox_needs_the_token_and_answers_an_ack(w):
    c = Client()
    url = f"/api/v1/laboratory_analyzers/inbox/{w.an.pk}"
    assert c.post(url, HL7, content_type="text/plain", HTTP_AUTHORIZATION="Bearer nope").status_code == 404
    r = c.post(url, HL7, content_type="text/plain", HTTP_AUTHORIZATION=f"Bearer {w.an.token}")
    assert r.status_code == 200 and "MSA|AA|M1" in r.content.decode()


def test_demo_run_and_rights(w):
    m = s.demo(w.manager, w.a.pk, w.an.pk)
    assert m.filled == 2 and LabResult.objects.filter(request=w.req, value=None, text_value="").count() == 0
    from omni.testing import UserFactory
    with pytest.raises(Exception):  # noqa: B017 - omni PermissionDenied
        s.save(UserFactory(), w.a.pk, {"name": "X"})
    ov = s.overview(w.manager, w.a.pk)
    assert ov["analyzers"][0]["token"] == w.an.token and ov["messages"][0]["channel"] == "demo"
