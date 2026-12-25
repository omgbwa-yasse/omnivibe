"""Add-on payroll_payslip_email: RG01–RG04 and the PDF protection."""

import hashlib
import re

import pytest
from django.core import mail

from addons.payroll_payslip_email import protect as pr
from addons.payroll_payslip_email import services as s
from addons.payroll_payslip_email.models import Sending
from modules.attendance.tests.conftest import company  # noqa: F401 — fixture reused
from modules.documents.pdf import PdfDocument
from modules.payroll.services import period
from modules.payroll.tests.conftest import month_back, pay  # noqa: F401 — fixtures reused
from omni.vertical_testing import client

pytestmark = pytest.mark.django_db


def test_protect_checks_user_password():
    doc = PdfDocument(title="Bulletin (mars)")
    doc.new_page().text(40, 800, "Net à payer 250 000")
    out = pr.protect(doc.render(), "01021990")
    assert b"/Encrypt" in out and b"Net" not in out and b"mars" not in out
    o = bytes.fromhex(re.search(rb"/O <([0-9a-f]+)>", out).group(1).decode())
    u = bytes.fromhex(re.search(rb"/U <([0-9a-f]+)>", out).group(1).decode())
    doc_id = bytes.fromhex(re.search(rb"/ID \[<([0-9a-f]+)>", out).group(1).decode())

    def accepts(pw):  # algorithm 6 of ISO 32000-1: the password opens the file when U matches
        return pr._user_entry(pr.file_key(pw, o, doc_id), doc_id)[:16] == u[:16]

    assert accepts("01021990") and not accepts("bad")
    assert hashlib.md5(pr.PAD).digest()  # padding constant sanity


@pytest.fixture
def closed(pay):  # noqa: F811
    start = month_back(3)
    per = period.open_period(actor=pay.clerk, entity_id=pay.hq.pk, year=start.year, month=start.month)
    period.calculate(actor=pay.clerk, period=per)
    period.validate(actor=pay.pay_manager, period=per)
    period.close(actor=pay.pay_manager, period=per)
    per.refresh_from_db()
    pay.per = per
    return pay


def test_rg02_rg03_rg04_send_once(closed):
    slips = list(closed.per.payslips.select_related("employee"))
    first = slips[0].employee
    first.work_email, first.personal_email = "", ""
    first.save(update_fields=["work_email", "personal_email"])
    for slip in slips[1:]:
        slip.employee.work_email = f"agent{slip.pk}@exemple.cm"
        slip.employee.save(update_fields=["work_email"])
    res = s.send(closed.per)
    assert res == {"sent": len(slips) - 1, "failed": 1}
    assert len(mail.outbox) == len(slips) - 1 and mail.outbox[0].attachments[0][1].startswith(b"%PDF-1.6")
    assert Sending.objects.get(payslip=slips[0]).error == "Aucune adresse email"
    assert s.send(closed.per) == {"sent": 0, "failed": 1}  # only the failed one is retried


def test_api_masks_addresses(closed):
    slip = closed.per.payslips.select_related("employee").first()
    slip.employee.work_email = "paul.mbarga@exemple.cm"
    slip.employee.save(update_fields=["work_email"])
    r = client(closed.pay_manager).get(f"/api/v1/payroll_payslip_email/periods/{closed.per.pk}")
    assert r.status_code == 200 and "p***@exemple.cm" in r.content.decode() and "paul.mbarga" not in r.content.decode()
