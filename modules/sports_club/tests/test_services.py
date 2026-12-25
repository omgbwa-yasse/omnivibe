import datetime as dt

import pytest
from django.utils import timezone

from modules.memberships import services as mem
from modules.memberships.models import MembershipCategory
from modules.sports_club import services as s
from modules.sports_club.models import AgeCategory, Competition, Season, Team
from omni.sector import RuleError
from omni.sector_testing import shop_world

pytestmark = pytest.mark.django_db


def test_licence_teams_matches_standings():
    w = shop_world()
    season = Season.objects.create(entity=w.entity, name="2026", start_date=dt.date(2026, 9, 1),
                                   end_date=dt.date(2027, 6, 30))
    u17 = AgeCategory.objects.create(entity=w.entity, code="u17", name="U17", min_age=15, max_age=16)
    AgeCategory.objects.create(entity=w.entity, code="sen", name="Seniors", min_age=17, max_age=99)
    cat = MembershipCategory.objects.create(entity=w.entity, code="j", name="Joueur", dues_amount=10000)
    m = mem.join(contact=w.contact("Joueur"), category=cat, birth_date=dt.date(2010, 3, 1))
    with pytest.raises(RuleError):
        s.issue_licence(member=m, season=season)
    mem.pay_dues(m)
    lic = s.issue_licence(member=m, season=season)
    assert lic.category == u17 and lic.number
    a = Team.objects.create(entity=w.entity, name="Club U17", season=season, category=u17)
    b = Team.objects.create(entity=w.entity, name="Rival U17", season=season, category=u17, external=True)
    s.add_player(a, licence=lic)
    comp = Competition.objects.create(entity=w.entity, name="Championnat", season=season)
    comp.teams.add(a, b)
    k = timezone.now() + dt.timedelta(days=3)
    m1 = s.schedule(competition=comp, home=a, away=b, kickoff=k)
    with pytest.raises(RuleError):
        s.schedule(competition=comp, home=b, away=a, kickoff=k + dt.timedelta(hours=2))
    s.record_result(m1, home_score=2, away_score=1)
    table = s.standings(comp)
    assert table[0]["team"] == "Club U17" and table[0]["points"] == 3 and table[1]["lost"] == 1
