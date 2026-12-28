"""analytic_allocation_keys: percentages sum to 100, applied to a rule."""
from decimal import Decimal

import pytest

from addons.analytic_allocation_keys import services as s
from addons.analytic_allocation_keys.models import Key, KeyValue
from modules.analytic import services as an
from modules.analytic.tests.conftest import a  # noqa: F401
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_key(a):  # noqa: F811
    rule = an.save_rule(actor=a.boss, axis=a.axis, name="Loyers", account_prefix="622",
                        shares=[{"section_id": a.adm.pk, "percent": "100"}])
    k = Key.objects.create(entity=a.entity, name="Surfaces", axis=a.axis, rule=rule)
    with pytest.raises(RuleError):
        s.compute(k)
    KeyValue.objects.create(entity=a.entity, key=k, section=a.adm, quantity=1)
    KeyValue.objects.create(entity=a.entity, key=k, section=a.tech, quantity=2)
    s.apply(k, actor=a.boss)
    total = sum(Decimal(p["percent"]) for p in k.percentages)
    assert total == 100 and {p["section"] for p in k.percentages} == {"adm", "tech"}
    shares = {sh.section_id: sh.percent for sh in rule.shares.all()}
    assert shares[a.tech.pk] == Decimal("66.6667") and shares[a.adm.pk] == Decimal("33.3333")
