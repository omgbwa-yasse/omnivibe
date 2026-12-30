"""What a member does in the portal is really saved: meeting answers, registrations, volunteering, votes."""
import datetime as dt

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from addons.associations_elections.models import BallotChoice, BallotVoter, OnlineBallot
from addons.associations_portal.models import (
    ActivityRegistration,
    DuesPledge,
    MeetingReply,
    MemberRight,
    PortalAccount,
    PortalProfile,
)
from addons.associations_volunteers.models import MissionApplication, VolunteerMission
from modules.associations.models import (
    Activity,
    Association,
    AssociationType,
    Candidacy,
    DuesLine,
    Election,
    Meeting,
    MeetingAttendance,
    Member,
    MemberCategory,
    Office,
    Organ,
)
from omni.testing import contact
from omni.vertical_testing import client, world

pytestmark = pytest.mark.django_db
P = "/api/v1/associations_portal"
NOW = timezone.now


@pytest.fixture
def w(db):
    w = world("associations", "associations_portal", "associations_elections", "associations_volunteers")
    w.kind = AssociationType.objects.get(entity=w.a, code="quartier")
    w.asso = Association.objects.create(entity=w.a, code="ASS-V", name="Votants", type=w.kind, legal_form="de_facto")
    w.other = Association.objects.create(entity=w.a, code="ASS-W", name="Voisins", type=w.kind, legal_form="de_facto")
    w.category = MemberCategory.objects.filter(entity=w.a, votes=True).first()

    def member(name, asso=None, **kw):
        m = Member.objects.create(entity=w.a, association=asso or w.asso, contact=contact(w.a, name), status="active",
                                  category=kw.pop("category", w.category), applied_on=dt.date.today(),
                                  admitted_on=dt.date.today(), number=name[:10], **kw)
        user = get_user_model().objects.create_user(username=name, password="x", email=f"{name}@example.test")
        PortalAccount.objects.create(entity=w.a, member=m, user=user, email=user.email, status="active")
        return m, client(user)

    w.join = member
    w.member, w.me = member("Awa")
    w.second, w.you = member("Brice")
    return w


def me(w, api=None):
    rows = (api or w.me).get(f"{P}/me").json()["accounts"]
    return next(r for r in rows if r["association"]["id"] == w.asso.pk)


def post(api, path, member, **data):
    return api.post(f"{P}/{path}", {"member_id": member.pk, **data}, format="json")


def _meeting(w, asso):
    organ = Organ.objects.create(entity=w.a, association=asso, kind="assembly", name="AG")
    return Meeting.objects.create(entity=w.a, association=asso, organ=organ, title="AG", agenda="x", status="convened",
                                  starts_at=NOW() + dt.timedelta(days=5))


def test_meeting_answer_is_saved_and_changed_without_touching_the_quorum(w):
    mt = _meeting(w, w.asso)
    assert post(w.me, "meetings/rsvp", w.member, meeting_id=mt.pk, intention="present").status_code == 201
    assert me(w)["meetings"][0]["reply"] == "present"
    assert post(w.me, "meetings/rsvp", w.member, meeting_id=mt.pk, intention="absent").status_code == 201
    assert MeetingReply.objects.get().intention == "absent"
    assert me(w, w.you)["meetings"][0]["reply"] is None
    assert not MeetingAttendance.objects.exists()


def test_meeting_answer_refused(w):
    foreign, past = _meeting(w, w.other), _meeting(w, w.asso)
    Meeting.objects.filter(pk=past.pk).update(starts_at=NOW() - dt.timedelta(hours=1))
    for pk, intention in ((foreign.pk, "present"), (past.pk, "present"), ("abc", "present"), (None, "present"),
                          (_meeting(w, w.asso).pk, "maybe")):
        assert post(w.me, "meetings/rsvp", w.member, meeting_id=pk, intention=intention).status_code == 422
    assert not MeetingReply.objects.exists()


def test_activity_registration_and_cancellation(w):
    a = Activity.objects.create(entity=w.a, association=w.asso, title="Sortie",
                                start=dt.date.today() + dt.timedelta(days=3))
    foreign = Activity.objects.create(entity=w.a, association=w.other, title="Autre", start=a.start)
    for _i in range(2):                                           # twice: one registration only
        assert post(w.me, "activities/participate", w.member, activity_id=a.pk).status_code == 201
    post(w.you, "activities/participate", w.second, activity_id=a.pk)
    row = me(w)["activities"][0]
    assert (row["registered"], row["registrations"]) == (True, 2)
    assert post(w.me, "activities/participate", w.member, activity_id=a.pk, cancel=True).status_code == 201
    row = me(w)["activities"][0]
    assert (row["registered"], row["registrations"]) == (False, 1)
    assert post(w.me, "activities/participate", w.member, activity_id=a.pk, cancel=True).status_code == 422
    assert post(w.me, "activities/participate", w.member, activity_id=foreign.pk).status_code == 422
    assert ActivityRegistration.objects.count() == 2


def test_suspended_member_and_other_people_are_refused(w):
    a = Activity.objects.create(entity=w.a, association=w.asso, title="Sortie", start=dt.date.today())
    assert post(w.you, "activities/participate", w.member, activity_id=a.pk).status_code == 404
    Member.objects.filter(pk=w.member.pk).update(status="suspended")
    assert post(w.me, "activities/participate", w.member, activity_id=a.pk).status_code == 422
    assert not ActivityRegistration.objects.exists()


def test_volunteer_application_up_to_the_last_seat(w):
    ms = VolunteerMission.objects.create(entity=w.a, association=w.asso, title="Accueil", seats=1,
                                         starts_on=dt.date.today() + dt.timedelta(days=2))
    for api, m in ((w.me, w.member), (w.you, w.second)):
        assert post(api, "volunteers/apply", m, mission_id=ms.pk).status_code == 201
    first, second = (MissionApplication.objects.get(member=m) for m in (w.member, w.second))
    url = "/api/v1/associations_volunteers/applications"
    assert w.api.post(f"{url}/{first.pk}/accept", {}, format="json").status_code == 200
    assert w.api.post(f"{url}/{second.pk}/accept", {}, format="json").status_code == 422
    row = me(w)["volunteer_missions"][0]
    assert (row["application"], row["seats_left"]) == ("accepted", 0)
    assert post(w.me, "volunteers/apply", w.member, mission_id=ms.pk, cancel=True).status_code == 201
    assert w.api.post(f"{url}/{second.pk}/accept", {}, format="json").status_code == 200
    assert post(w.me, "volunteers/apply", w.member, mission_id=ms.pk).status_code == 422   # full again
    assert me(w)["volunteer_missions"][0]["application"] == "withdrawn"


def _ballot(w, **kw):
    organ = Organ.objects.create(entity=w.a, association=w.asso, kind="board", name="Bureau")
    offices = list(Office.objects.filter(entity=w.a).order_by("pk")[:2])
    election = Election.objects.create(entity=w.a, association=w.asso, organ=organ, title="Bureau",
                                       date=dt.date.today(), status="voting")
    for office in offices:
        for m in (w.member, w.second):
            Candidacy.objects.create(entity=w.a, election=election, office=office, member=m)
    values = {"two_factor": False, "starts_at": NOW() - dt.timedelta(hours=1),
              "ends_at": NOW() + dt.timedelta(days=1), **kw}
    return OnlineBallot.objects.create(entity=w.a, election=election, **values)


def _run(w, ballot, action, **data):
    return w.api.post(f"/api/v1/associations_elections/ballots/{ballot.pk}/{action}", data, format="json")


def _choices(w, api, pick):
    """One line per office: the named candidate, or None for a blank vote."""
    offices = me(w, api)["elections"][0]["offices"]
    return {str(o["id"]): next(c["id"] for c in o["choices"] if c["candidate"] == pick) for o in offices}


def _vote(w, api, m, ballot, pick="Awa", **kw):
    return post(api, "elections/vote", m, ballot_id=ballot.pk, choices=_choices(w, api, pick), **kw)


def test_secret_vote_from_opening_to_proclamation(w):
    third, api3 = w.join("Chantal")
    b = _ballot(w)
    assert me(w)["elections"][0]["phase"] == "upcoming"
    assert _run(w, b, "open").status_code == 200
    seen = me(w)["elections"][0]
    assert (seen["phase"], seen["can_vote"], len(seen["offices"])) == ("open", True, 2)

    assert _vote(w, w.me, w.member, b, "Awa").status_code == 201
    assert _vote(w, w.me, w.member, b, "Brice").status_code == 422            # one vote each
    assert _vote(w, w.you, w.second, b, "Awa").status_code == 201
    seen = me(w)["elections"][0]
    assert (seen["voted"], seen["can_vote"]) == (True, False)
    assert all("votes" not in c for o in seen["offices"] for c in o["choices"])   # no running count

    election_url = f"/api/v1/associations/elections/{b.election_id}/proclaim"
    assert _run(w, b, "close").status_code == 422                             # a member may still vote
    assert w.api.post(election_url, {}, format="json").status_code == 422     # ballot still open
    assert _vote(w, api3, third, b, None).status_code == 201                  # blank vote
    assert _run(w, b, "close").status_code == 200

    b.refresh_from_db()
    assert (b.electors, b.turnout, b.status) == (3, 3, "closed")
    assert sorted(Candidacy.objects.filter(election=b.election).values_list("votes", flat=True)) == [0, 0, 2, 2]
    assert all(v.choices == {} and v.detail == "" for v in BallotVoter.objects.all())
    assert w.api.post(election_url, {}, format="json").status_code == 200
    seen = me(w)["elections"][0]
    assert {c["candidate"] for o in seen["offices"] for c in o["choices"] if c["elected"]} == {"Awa"}


def test_open_ballot_keeps_the_choices_and_shows_them_after_closing(w):
    b = _ballot(w, secret=False)
    _run(w, b, "open")
    assert _vote(w, w.me, w.member, b).status_code == 201
    assert BallotVoter.objects.get().detail == ""
    OnlineBallot.objects.filter(pk=b.pk).update(ends_at=NOW())
    assert _run(w, b, "close").status_code == 200
    assert "Awa" in BallotVoter.objects.get().detail


def test_votes_refused(w):
    b = _ballot(w)
    outsider, api_out = w.join("Didier", asso=w.other)
    quiet = MemberCategory.objects.create(entity=w.a, code="sans-voix", name="Sans voix", votes=False)
    mute, api_mute = w.join("Eric", category=quiet)
    assert post(w.me, "elections/vote", w.member, ballot_id=b.pk, choices={}).status_code == 422       # not opened
    _run(w, b, "open")
    choices = _choices(w, w.me, "Awa")
    lines = list(choices.values())
    first = next(iter(choices))
    for bad in ({}, {first: choices[first]}, {k: 0 for k in choices}, dict(zip(choices, reversed(lines))),
                "approve", {k: None for k in choices}, [1, 2]):
        assert post(w.me, "elections/vote", w.member, ballot_id=b.pk, choices=bad).status_code == 422, bad
    for api, m in ((api_out, outsider), (api_mute, mute)):
        assert post(api, "elections/vote", m, ballot_id=b.pk, choices=choices).status_code == 422
    OnlineBallot.objects.filter(pk=b.pk).update(ends_at=NOW())
    assert post(w.me, "elections/vote", w.member, ballot_id=b.pk, choices=choices).status_code == 422
    assert not BallotVoter.objects.exists() and not BallotChoice.objects.filter(votes__gt=0).exists()


def test_ballot_with_two_factor_needs_the_code(w, monkeypatch):
    b = _ballot(w, two_factor=True)
    _run(w, b, "open")
    assert "two_factor" in _vote(w, w.me, w.member, b).json()["errors"]
    monkeypatch.setattr("omni.core.two_factor.is_enabled", lambda user: True)
    monkeypatch.setattr("omni.core.two_factor.check", lambda *, user, code: code == "123456")
    assert "code" in _vote(w, w.me, w.member, b, code="000000").json()["errors"]
    assert _vote(w, w.me, w.member, b, code="123456").status_code == 201


def test_an_open_ballot_is_frozen(w):
    b = _ballot(w)
    url = f"/api/v1/associations_elections/ballots/{b.pk}"
    assert w.api.patch(url, {"secret": False}, format="json").status_code == 200
    assert _run(w, b, "open").status_code == 200
    assert w.api.patch(url, {"secret": True}, format="json").status_code == 422
    assert w.api_nobody.post(f"{url}/close", {}, format="json").status_code == 403


def test_portal_off_or_add_on_off_for_the_association(w):
    b = _ballot(w)
    _run(w, b, "open")
    choices = _choices(w, w.me, "Awa")
    w.asso.enabled_addons = ["associations_portal"]
    w.asso.save()
    assert me(w)["elections"] == []
    assert post(w.me, "elections/vote", w.member, ballot_id=b.pk, choices=choices).status_code == 422


SOON = dt.date.today() + dt.timedelta(days=20)
PLEDGE = {"label": "Trimestre 1", "period": "quarterly", "amount": "5000", "due_date": SOON.isoformat()}


def _treasurer(w):
    m, api = w.join("Tresor")
    MemberRight.objects.create(entity=w.a, member=m, profile=PortalProfile.objects.get(entity=w.a, code="tresorier"))
    return api, f"{P}/manage/{w.asso.pk}/pledges"


def test_a_promise_is_owed_only_once_the_treasurer_accepts_it(w):
    api, url = _treasurer(w)
    assert post(w.me, "dues/engage", w.member, **PLEDGE).status_code == 201
    assert post(w.me, "dues/engage", w.member, **PLEDGE).status_code == 422          # double click
    seen = me(w)
    assert seen["dues"] == [] and [p["status"] for p in seen["dues_pledges"]] == ["pending"]
    pk = DuesPledge.objects.get().pk
    assert w.me.get(url).status_code == 403                                          # not a treasurer
    assert w.me.post(f"{url}/{pk}/accept", {}, format="json").status_code == 403
    assert [r["id"] for r in api.get(url).json()["data"]] == [pk]
    r = api.post(f"{url}/{pk}/accept", {}, format="json")
    assert r.status_code == 200, r.content
    line = DuesLine.objects.get()
    assert (line.member, line.amount, line.due_date, line.call.expected) == (w.member, 5000, SOON, 5000)
    seen = me(w)
    assert (seen["dues"][0]["balance"], seen["dues_pledges"]) == ("5000.00", [])
    assert api.post(f"{url}/{pk}/accept", {}, format="json").status_code == 409      # one due only
    paid = api.post(f"{P}/manage/{w.asso.pk}/payments", {
        "member_id": w.member.pk, "line_id": line.pk, "kind": "dues", "date": dt.date.today().isoformat(),
        "amount": "5000", "currency": "XAF", "method": "cash"}, format="json")
    assert paid.status_code == 201, paid.content
    line.refresh_from_db()
    assert line.status == "paid" and me(w)["dues"] == []


def test_a_promise_is_declined_with_a_reason_or_withdrawn(w):
    api, url = _treasurer(w)
    post(w.me, "dues/engage", w.member, **PLEDGE)
    pk = DuesPledge.objects.get().pk
    assert api.post(f"{url}/{pk}/decline", {}, format="json").status_code == 422
    assert api.post(f"{url}/{pk}/decline", {"reason": "Déjà réglé"}, format="json").status_code == 200
    assert me(w)["dues_pledges"][0]["reason"] == "Déjà réglé"
    assert post(w.me, "dues/engage", w.member, pledge_id=pk, cancel=True).status_code == 422
    second = post(w.me, "dues/engage", w.member, **PLEDGE).json()["id"]
    assert post(w.you, "dues/engage", w.second, pledge_id=second, cancel=True).status_code == 422
    assert post(w.me, "dues/engage", w.member, pledge_id=second, cancel=True).status_code == 201
    assert api.post(f"{url}/{second}/accept", {}, format="json").status_code == 409
    assert not DuesLine.objects.exists()


def test_promises_refused(w):
    past = (dt.date.today() - dt.timedelta(days=1)).isoformat()
    for bad in ({"label": " "}, {"amount": "0"}, {"amount": "-5"}, {"amount": "NaN"}, {"amount": "Infinity"},
                {"amount": "1" * 30}, {"amount": "abc"}, {"due_date": past}, {"due_date": "demain"},
                {"period": "entry"}, {"period": None}, {"label": "x" * 121}):
        assert post(w.me, "dues/engage", w.member, **{**PLEDGE, **bad}).status_code == 422, bad
    Member.objects.filter(pk=w.member.pk).update(status="suspended")
    assert post(w.me, "dues/engage", w.member, **PLEDGE).status_code == 422
    assert not DuesPledge.objects.exists()
