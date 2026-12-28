from decimal import Decimal

import pytest

from addons.products_variants import services as s
from addons.products_variants.models import Attribute, Template, Value
from modules.products import permissions as P
from modules.products import services as svc
from omni.sector import RuleError
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder

pytestmark = pytest.mark.django_db


def test_generate_real_articles():
    ent = EntityFactory(currency="XAF")
    mgr = holder(PositionFactory(unit=UnitFactory(entity=ent)), *P.ALL)
    base = svc.create_product(actor=mgr, entity_id=ent.id, name="T-shirt", code="TSH", sale_price="5000")
    size = Attribute.objects.create(entity=ent, name="Taille", code="taille")
    color = Attribute.objects.create(entity=ent, name="Couleur", code="couleur")
    for c, n in (("M", "M"), ("L", "L")):
        Value.objects.create(entity=ent, attribute=size, code=c, name=n, price_extra=Decimal("500") if c == "L" else 0)
    Value.objects.create(entity=ent, attribute=color, code="rouge", name="Rouge")
    t = Template.objects.create(entity=ent, product=base)
    t.attributes.set([size, color])
    s.generate(t, actor=mgr)
    rows = {r["code"]: r for r in s.variants_of(base)}
    assert set(rows) == {"TSH-ROUGE-M", "TSH-ROUGE-L"} or set(rows) == {"TSH-M-ROUGE", "TSH-L-ROUGE"}
    assert sorted(Decimal(r["price"]) for r in rows.values()) == [Decimal("5000"), Decimal("5500")]
    s.generate(t, actor=mgr)
    assert len(s.variants_of(base)) == 2                                  # idempotent
    v = t.variants.first().product
    t2 = Template.objects.create(entity=ent, product=v)
    t2.attributes.set([size])
    with pytest.raises(RuleError):
        s.generate(t2, actor=mgr)
