"""Module 109: packages, sessions (done, no-show, cancellation notice), overlap, billing, isolation."""
import datetime as dt
from decimal import Decimal

import pytest
from django.utils import timezone

from modules.paramedical import defaults
from modules.paramedical import services as s
from modules.paramedical.models import ClientFile, Discipline, Package, Session
from modules.paramedical.workflows import session_flow
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, world


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("paramedical")
    defaults.install(w.a)
    w.physio = Discipline.objects.get(entity=w.a, code="physio")
    w.file = ClientFile.objects.create(entity=w.a, contact=contact(w.a, "Eric Mvondo", kind="person"),
                                       discipline=w.physio, opened_on=timezone.localdate())
    return w


def sess(w, hours=48, who=None):
    x = Session(entity=w.a, file=w.file, starts_at=timezone.now() + dt.timedelta(hours=hours), practitioner=who)
    s.validate_session(x)
    x.save()
    return x


def test_contract(w):
    assert_contract("paramedical")
    assert_defaults_idempotent("paramedical", w.a)


def test_package_consumed_then_billed(w):
    pk = Package(entity=w.a, file=w.file, sessions=1, price=Decimal("7000"))
    s.validate_package(pk)
    pk.save()
    assert s.bill_package(pk, w.manager).invoice.state == "posted"
    with pytest.raises(Exception, match="RG01"):
        s.bill_package(Package.objects.get(pk=pk.pk), w.manager)
    a = session_flow.run(sess(w), "done", actor=w.manager)
    assert a.package_id == pk.pk and Package.objects.get(pk=pk.pk).used == 1
    b = session_flow.run(sess(w, 72), "done", actor=w.manager)
    assert b.package_id is None and b.invoice.lines.first().unit_price == Decimal("8000.00")


def test_rg02_overlap_rg04_rg05(w):
    sess(w, 48, w.manager)
    with pytest.raises(Exception, match="RG02"):
        sess(w, 48.25, w.manager)
    late = sess(w, 3)
    with pytest.raises(Exception, match="RG05"):
        session_flow.run(late, "cancel", actor=w.manager, data={"reason": "malade"})
    late = session_flow.run(late, "no_show", actor=w.manager)
    assert late.invoice is not None                                     # P02 charged
    early = session_flow.run(sess(w, 100), "cancel", actor=w.manager, data={"reason": "voyage"})
    assert early.invoice is None


def test_api_isolation(w):
    assert w.api_nobody.get("/api/v1/paramedical/files").json()["total"] == 0
    assert w.api_b.get(f"/api/v1/paramedical/files/{w.file.pk}").status_code == 404
