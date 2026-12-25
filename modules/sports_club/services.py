"""Module 110 Club sportif / fédération.

RG01 a licence needs a member in good standing (79) and is issued once per season; RG02 the category
follows the age on 1 January of the season start year; RG03 a player joins a team of their category and
season only; RG04 a team plays at most one match per day; home ≠ away; RG05 results only for scheduled
matches; standings: win P02, draw P03, then goal difference, goals for.
"""
from __future__ import annotations

import datetime as dt

from django.db import transaction
from django.db.models import Q

from modules.memberships import services as memberships
from omni.core.settings import get_setting
from omni.sector import RuleError, assign_number, emit, transition

from .models import AgeCategory, Competition, Licence, Match, Season, Team


def category_for(entity, birth_date: dt.date, season: Season) -> AgeCategory:
    age = memberships.age_on(birth_date, dt.date(season.start_date.year, 1, 1))
    cat = AgeCategory.objects.filter(entity=entity, min_age__lte=age, max_age__gte=age).order_by("max_age").first()
    if cat is None:
        raise RuleError("RG02", f"Aucune catégorie pour l'âge {age}.")
    return cat


@transaction.atomic
def issue_licence(*, member, season: Season, medical_certificate_date=None, actor=None) -> Licence:
    if not memberships.is_in_good_standing(member):
        raise RuleError("RG01", "Adhérent non à jour de cotisation.")
    if Licence.objects.filter(member=member, season=season).exists():
        raise RuleError("RG01", "Licence déjà délivrée pour cette saison.")
    if not member.birth_date:
        raise RuleError("RG02", "Date de naissance requise.")
    lic = Licence(entity=season.entity, member=member, season=season,
                  category=category_for(season.entity, member.birth_date, season),
                  medical_certificate_date=medical_certificate_date, created_by=actor)
    assign_number(lic, name="club.licence", pattern=get_setting("sports_club", "numbering.licence_pattern",
                                                                entity=season.entity))
    lic.save()
    emit("club.licence_issued", lic)
    return lic


def add_player(team: Team, *, licence: Licence, actor=None) -> Team:
    if licence.season_id != team.season_id or licence.category_id != team.category_id:
        raise RuleError("RG03", "Catégorie ou saison différente de l'équipe.")
    team.players.add(licence)
    return team


@transaction.atomic
def schedule(*, competition: Competition, home: Team, away: Team, kickoff: dt.datetime, venue: str = "",
             actor=None) -> Match:
    if home == away:
        raise RuleError("RG04", "Une équipe ne joue pas contre elle-même.")
    day = kickoff.date()
    clash = Match.objects.filter(Q(home__in=[home, away]) | Q(away__in=[home, away]), kickoff__date=day) \
        .exclude(state="postponed")
    if clash.exists():
        raise RuleError("RG04", "Une des équipes joue déjà ce jour-là.")
    m = Match.objects.create(entity=competition.entity, competition=competition, home=home, away=away,
                             kickoff=kickoff, venue=venue, created_by=actor)
    emit("club.match_scheduled", m)
    return m


@transaction.atomic
def record_result(m: Match, *, home_score: int, away_score: int, actor=None) -> Match:
    transition(m, "played", allowed={"scheduled"}, action="record_result")
    m.home_score, m.away_score = int(home_score), int(away_score)
    m.save()
    emit("club.match_played", m, score=f"{m.home_score}-{m.away_score}")
    return m


def standings(competition: Competition) -> list[dict]:
    win = int(get_setting("sports_club", "standings.points_win", entity=competition.entity))
    draw = int(get_setting("sports_club", "standings.points_draw", entity=competition.entity))
    table: dict[int, dict] = {}

    def row(t):
        return table.setdefault(t.pk, {"team": t.name, "played": 0, "won": 0, "drawn": 0, "lost": 0, "gf": 0,
                                       "ga": 0, "points": 0})
    for t in competition.teams.all():
        row(t)
    for m in competition.matches.filter(state="played").select_related("home", "away"):
        for t, gf, ga in ((m.home, m.home_score, m.away_score), (m.away, m.away_score, m.home_score)):
            r = row(t)
            r["played"] += 1
            r["gf"] += gf
            r["ga"] += ga
            if gf > ga:
                r["won"] += 1
                r["points"] += win
            elif gf == ga:
                r["drawn"] += 1
                r["points"] += draw
            else:
                r["lost"] += 1
    return sorted(table.values(), key=lambda r: (-r["points"], -(r["gf"] - r["ga"]), -r["gf"], r["team"]))
