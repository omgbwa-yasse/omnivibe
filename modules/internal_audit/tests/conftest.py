"""A company: chief audit executive, two auditors (one sits in Purchasing), the Purchasing manager (auditee),
a buyer (action owner), the audit committee, an outsider."""
from __future__ import annotations

import datetime as dt
from types import SimpleNamespace

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from modules.internal_audit import defaults
from modules.internal_audit import permissions as P
from modules.internal_audit.models import AuditType
from modules.internal_audit.services import audits as svc
from modules.internal_audit.services import references as refs
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder


@pytest.fixture
def co(db):
    ent = EntityFactory(name="Brasseries du Littoral", code="BDL")
    other = EntityFactory(name="Autre", code="AUT")
    audit_unit = UnitFactory(entity=ent, name="Audit interne")
    purchasing = UnitFactory(entity=ent, name="Achats")
    defaults.install(ent)
    defaults.install(other)
    cae = holder(PositionFactory(unit=audit_unit, title="Directrice de l'audit"), *P.ALL, "quality.declare")
    auditor = holder(PositionFactory(unit=audit_unit, title="Auditeur"), P.AUDIT, "quality.declare")
    buyer_auditor = holder(PositionFactory(unit=purchasing, title="Contrôleur achats"), P.AUDIT)
    auditee = holder(PositionFactory(unit=purchasing, title="Directeur des achats"))
    buyer = holder(PositionFactory(unit=purchasing, title="Acheteur"))
    committee = holder(PositionFactory(unit=audit_unit, title="Président du comité d'audit"), P.VIEW, P.REPORT)
    outsider = holder(PositionFactory(unit=UnitFactory(entity=other, name="X")), *P.ALL)
    ops = AuditType.objects.get(entity=ent, code="operational")
    area = refs.save_area(actor=cae, entity_id=ent.id, code="purchasing", labels={"fr": "Achats"}, risk="high",
                          unit_id=purchasing.id, owner_id=auditee.pk)

    def audit(**kw):
        kw.setdefault("title", "Audit du processus achats")
        kw.setdefault("type_id", ops.id)
        kw.setdefault("lead_id", auditor.pk)
        kw.setdefault("area_id", area.id)
        kw.setdefault("planned_start", timezone.localdate() + dt.timedelta(days=7))
        return svc.create_audit(actor=kw.pop("actor", cae), entity_id=kw.pop("entity_id", ent.id), **kw)

    return SimpleNamespace(ent=ent, other=other, audit_unit=audit_unit, purchasing=purchasing, cae=cae,
                           auditor=auditor, buyer_auditor=buyer_auditor, auditee=auditee, buyer=buyer,
                           committee=committee, outsider=outsider, ops=ops, area=area, audit=audit)


def api_as(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    client.credentials(HTTP_ACCEPT_LANGUAGE="en")
    return client


@pytest.fixture(autouse=True)
def english():
    """Messages are asserted in English; the French catalogue has its own test."""
    from django.utils import translation
    with translation.override("en"):
        yield
