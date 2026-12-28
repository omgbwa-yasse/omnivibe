"""hr_documents: RG01–RG04."""
import pytest

from addons.hr_documents import services as s
from addons.hr_documents.models import Certificate
from modules.attendance.tests.conftest import company  # noqa: F401 — fixture reused
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_certificates(company):  # noqa: F811
    att = Certificate.objects.create(entity=company.hq, employee=company.alice, kind="employment", purpose="banque")
    s.issue(att)
    assert att.state == "issued" and att.number.startswith("ATT-")
    assert "ALICE" in att.body and "Comptable" in att.body and "banque" in att.body
    with pytest.raises(RuleError, match="RG04"):
        s.issue(att)

    work = Certificate.objects.create(entity=company.hq, employee=company.alice, kind="work")
    with pytest.raises(RuleError, match="RG02"):  # still employed
        s.issue(work)
    pay = Certificate.objects.create(entity=company.hq, employee=company.alice, kind="salary")
    with pytest.raises(RuleError, match="RG03"):  # no closed payslip
        s.issue(pay)
    with pytest.raises(RuleError, match="RG04"):
        s.refuse(pay)
    s.refuse(pay, reason="Aucun bulletin")
    assert pay.state == "refused"

    from django.utils import timezone
    company.alice.status, company.alice.left_on = "left", timezone.localdate()
    company.alice.save(update_fields=["status", "left_on"])
    s.issue(work)
    assert "libre de tout engagement" in work.body
    gone = Certificate.objects.create(entity=company.hq, employee=company.alice, kind="employment")
    with pytest.raises(RuleError, match="RG01"):
        s.issue(gone)
