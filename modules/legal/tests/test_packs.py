"""§3.8 — country packs of legal time limits: added with their legal basis, idempotent, never overwriting."""
from __future__ import annotations

import datetime as dt

from modules.legal import defaults, packs
from modules.legal.models import DeadlineRule
from modules.legal.services.references import compute_due
from omni.testing import EntityFactory


def test_ohada_pack_installed_with_legal_basis(db):
    ent = EntityFactory(name="Brasseries", code="BRA", country="CM")
    defaults.install(ent)
    rule = DeadlineRule.objects.get(entity=ent, code="ohada_opposition_ip")
    assert rule.duration == 15 and rule.legal_basis == "AUPSRVE, art. 10"
    assert DeadlineRule.objects.filter(entity=ent, code="appeal_1m").exists()        # templates kept
    assert not DeadlineRule.objects.filter(entity=ent, code__startswith="fr_").exists()
    ccja = DeadlineRule.objects.get(entity=ent, code="ohada_ccja")
    assert compute_due(ent.id, ccja, dt.date(2026, 3, 2)) >= dt.date(2026, 5, 2)


def test_pack_idempotent_and_keeps_customisation(db):
    ent = EntityFactory(name="Cabinet", code="CAB", country="FR")
    defaults.install(ent)
    DeadlineRule.objects.filter(entity=ent, code="fr_appeal").update(duration=2)      # admin's own choice
    assert packs.install(ent) == 0
    assert DeadlineRule.objects.get(entity=ent, code="fr_appeal").duration == 2
    assert DeadlineRule.objects.filter(entity=ent, code__startswith="fr_").count() == len(packs.FRANCE)


def test_no_pack_for_unknown_country(db):
    ent = EntityFactory(name="Ailleurs", code="AIL", country="CA")
    assert packs.install(ent) == 0
