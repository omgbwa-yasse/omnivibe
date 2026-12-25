"""Module 142 CRM: one test per rule (RG01–RG20) and per acceptance criterion of docs/02."""
import datetime as dt
from decimal import Decimal as D

import pytest
from django.core.exceptions import ValidationError
from django.test import Client
from django.utils import timezone

from modules.crm import services as s
from modules.crm.models import (
    Activity,
    ActivityType,
    CaptureForm,
    DuplicateCandidate,
    Enrollment,
    FormSubmission,
    Lead,
    LostReason,
    Opportunity,
    OpportunityLine,
    Pipeline,
    SalesTarget,
    SalesTeam,
    Sequence,
    Stage,
    StageChange,
    TeamMember,
    Territory,
)
from modules.crm.workflows import activity_flow, lead_flow, opportunity_flow
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting
from omni.testing import PositionFactory, UserFactory, contact, holder
from omni.vertical import EVENTS
from omni.vertical_testing import (
    assert_contract,
    assert_defaults_idempotent,
    assert_isolated,
    manifest,
    module_perms,
    world,
)

TODAY = timezone.localdate()


@pytest.fixture
def w(db):
    w = world("crm")
    w.pipeline = Pipeline.objects.get(entity=w.a, code="sales")
    w.stages = {st.code: st for st in w.pipeline.stages.all()}
    w.rep1 = holder(PositionFactory(unit=w.unit, title="Commercial 1"), *module_perms("crm"))
    w.rep2 = holder(PositionFactory(unit=w.unit, title="Commercial 2"), *module_perms("crm"))
    w.team = SalesTeam.objects.create(entity=w.a, code="dla", name="Douala")
    TeamMember.objects.create(entity=w.a, team=w.team, user=w.rep1)
    TeamMember.objects.create(entity=w.a, team=w.team, user=w.rep2)
    return w


def lead(w, **kw):
    kw.setdefault("email", "paul@acme.cm")
    return s.create_lead(entity_id=w.a.id, title=kw.pop("title", "Projet ERP"), actor=w.manager, **kw)


def opp(w, **kw):
    o = Opportunity(entity=w.a, name=kw.pop("name", "Affaire"), pipeline=w.pipeline,
                    stage=kw.pop("stage", w.stages["new"]), amount=D(kw.pop("amount", "1000000")), **kw)
    s.validate_opportunity(o)
    s.prepare_opportunity(o, True)
    o.save()
    StageChange.objects.create(entity=w.a, opportunity=o, to_stage=o.stage, amount=o.amount)
    return o


# ── Contract, defaults, isolation ─────────────────────────────────────────────────────────────


def test_contract_and_defaults(w):
    assert_contract("crm")
    assert_defaults_idempotent("crm", w.a)
    assert set(w.stages) == {"new", "qualified", "proposal", "negotiation", "won", "lost"}


def test_every_emitted_event_is_declared(w):
    declared = set(manifest("crm")["events"]["emits"])
    assert EVENTS["crm"] <= declared


def test_t10_isolation(w):
    ld = lead(w)
    assert_isolated(w.api_b, "crm/leads", ld.pk)


# ── Leads ─────────────────────────────────────────────────────────────────────────────────────


def test_rg01_numbering_and_rg02_reach(w):
    ld = lead(w)
    assert ld.number.startswith(f"PI-{TODAY.year}-")
    with pytest.raises(ValidationError):
        s.create_lead(entity_id=w.a.id, title="Sans moyen", email="", phone="")


def test_rg03_score_and_rating(w):
    cold = lead(w, email="a@x.cm")
    hot = lead(w, email="b@y.cm", phone="699000000", company_name="Acme", job_title="Directeur général",
               expected_revenue=D("2000000"))
    assert cold.rating == "cold" and cold.score == 10
    assert hot.score >= 60 and hot.rating == "hot"


def test_rg04_round_robin(w):
    owners = [lead(w, email=f"p{i}@acme{i}.cm").owner for i in range(4)]
    assert owners == [w.rep1, w.rep2, w.rep1, w.rep2]


def test_rg04_territory_and_limit(w):
    yde = Territory.objects.create(entity=w.a, code="yde", name="Yaoundé", cities=["Yaoundé"])
    team = SalesTeam.objects.create(entity=w.a, code="yde", name="Yaoundé", territory=yde)
    TeamMember.objects.create(entity=w.a, team=team, user=w.rep2, max_open_leads=1)
    first = lead(w, email="y1@a.cm", city="Yaoundé")
    assert first.team == team and first.owner == w.rep2
    second = lead(w, email="y2@b.cm", city="yaoundé")
    assert second.team == team and second.owner is None        # rep2 is at the limit


def test_rg05_duplicate_detected_and_merged(w):
    a = lead(w, email="dup@acme.cm", phone="")
    b = lead(w, email="DUP@acme.cm", phone="677112233")
    assert b.duplicate_of == a
    pair = DuplicateCandidate.objects.get(lead=b)
    kept = s.merge_candidate(pair, w.manager, {})
    a.refresh_from_db()
    assert kept == b and b.phone == "677112233"
    assert a.archived_at is not None and a.status == "disqualified"


def test_rg05_convert_refused_while_duplicate(w):
    lead(w, email="x@acme.cm")
    b = lead(w, email="x@acme.cm")
    with pytest.raises(ValidationError):
        lead_flow.run(b, "convert", actor=w.manager)
    lead_flow.run(b, "convert", actor=w.manager, data={"ignore_duplicate": True})


def test_rg07_convert_creates_account_contact_opportunity(w):
    ld = lead(w, contact_name="Paul Ekané", company_name="Acme SA", expected_revenue=D("500000"))
    lead_flow.run(ld, "qualify", actor=w.manager)
    ld = lead_flow.run(Lead.objects.get(pk=ld.pk), "convert", actor=w.manager)
    assert ld.status == "converted"
    assert ld.account.kind == "company" and ld.contact.company == ld.account
    o = ld.opportunity
    assert o.stage == w.stages["new"] and o.amount == D("500000") and o.number.startswith("OP-")


def test_rg08_account_by_domain(w):
    acme = contact(w.a, "Acme SA", kind="company")
    acme.email = "contact@acme.cm"
    acme.save()
    assert lead(w, email="jean@acme.cm").account == acme
    assert lead(w, email="jean@gmail.com").account is None       # public domain


def test_rg06_convert_unqualified_setting(w):
    set_setting("crm", "leads.convert_unqualified", False, actor=UserFactory(is_superuser=True), target_id=w.a.pk)
    ld = lead(w)
    with pytest.raises(ValidationError):
        lead_flow.run(ld, "convert", actor=w.manager)


def test_disqualify_needs_reason(w):
    ld = lead(w)
    with pytest.raises(ValidationError):
        lead_flow.run(ld, "disqualify", actor=w.manager)
    assert lead_flow.run(ld, "disqualify", actor=w.manager, data={"reason": "Étudiant"}).status == "disqualified"


# ── Opportunities ─────────────────────────────────────────────────────────────────────────────


def test_rg09_rg11_probability_and_weighted(w):
    o = opp(w, amount="2000000", stage=w.stages["proposal"])
    assert o.probability == D("50") and o.weighted_amount == D("1000000.00")


def test_rg09_stage_of_other_pipeline_refused(w):
    other = Pipeline.objects.create(entity=w.a, code="b", name="B")
    st = Stage.objects.create(entity=w.a, pipeline=other, code="x", name="X")
    with pytest.raises(ValidationError):
        opp(w, stage=st)


def test_rg10_move_stage_records_history(w):
    o = opp(w)
    s.move_stage(o, w.manager, {"stage_id": w.stages["negotiation"].pk})
    o.refresh_from_db()
    assert o.stage == w.stages["negotiation"] and o.probability == D("75")
    assert StageChange.objects.filter(opportunity=o).count() == 2
    with pytest.raises(ValidationError):
        s.move_stage(o, w.manager, {"stage_id": w.stages["won"].pk})


def test_rg12_checklist(w):
    w.stages["new"].checklist = ["contact"]
    w.stages["new"].save()
    o = opp(w)
    with pytest.raises(ValidationError):
        s.move_stage(o, w.manager, {"stage_id": w.stages["qualified"].pk})


def test_rg13_lost_reason_required(w):
    o = opp(w)
    with pytest.raises(ValidationError):
        opportunity_flow.run(o, "lose", actor=w.manager, data={"reason": "Trop cher"})
    reason = LostReason.objects.get(entity=w.a, code="price")
    o = opportunity_flow.run(o, "lose", actor=w.manager, data={"reason": "Trop cher", "lost_reason_id": reason.pk})
    assert o.status == "lost" and o.stage == w.stages["lost"] and o.weighted_amount == 0


def test_rg14_win_creates_quote_and_target(w):
    set_setting("crm", "opportunity.quote_on_win", True, actor=UserFactory(is_superuser=True), target_id=w.a.pk)
    client_co = contact(w.a, "Client SA", kind="company")
    o = opp(w, account=client_co, owner=w.rep1)
    OpportunityLine.objects.create(entity=w.a, opportunity=o, label="Licences", quantity=D("10"),
                                   unit_price=D("50000"), subtotal=D("500000"))
    o.refresh_from_db()
    assert o.amount == D("500000")
    target = SalesTarget.objects.create(entity=w.a, user=w.rep1, year=TODAY.year, month=TODAY.month,
                                        amount=D("1000000"))
    o = opportunity_flow.run(o, "win", actor=w.manager)
    assert o.status == "won" and o.quote.kind == "quote" and o.quote.total > 0
    s.refresh_targets(w.a.id)
    target.refresh_from_db()
    assert target.achieved == D("500000")


def test_rg15_reopen_and_closed_locked(w):
    o = opportunity_flow.run(opp(w, stage=w.stages["proposal"]), "win", actor=w.manager)
    assert o.is_final
    with pytest.raises(InvalidTransition):
        opportunity_flow.run(o, "win", actor=w.manager)
    o = opportunity_flow.run(o, "reopen", actor=w.manager)
    assert o.status == "open" and o.stage == w.stages["proposal"]


def test_rg20_stalled(w):
    o = opp(w)
    Opportunity.objects.filter(pk=o.pk).update(stage_changed_at=timezone.now() - dt.timedelta(days=20))
    assert s.mark_stalled(w.a.id) == 1
    o.refresh_from_db()
    assert o.is_stalled
    s.move_stage(o, w.manager, {"stage_id": w.stages["qualified"].pk})
    o.refresh_from_db()
    assert not o.is_stalled


def test_close_needs_right(w):
    o = opp(w)
    with pytest.raises(PermissionDenied):
        opportunity_flow.run(o, "win", actor=w.nobody)


# ── Activities and sequences ──────────────────────────────────────────────────────────────────


def test_rg17_activity_needs_target_and_next_activity(w):
    call = ActivityType.objects.get(entity=w.a, code="call")
    with pytest.raises(ValidationError):
        s.validate_activity(Activity(entity=w.a, type=call, subject="Appel"))
    o = opp(w)
    Activity.objects.create(entity=w.a, type=call, subject="Appel", due_on=TODAY + dt.timedelta(days=3),
                            opportunity=o)
    o.refresh_from_db()
    assert o.next_activity_on == TODAY + dt.timedelta(days=3)


def test_f13_done_marks_lead_contacted(w):
    ld = lead(w)
    call = ActivityType.objects.get(entity=w.a, code="call")
    act = Activity.objects.create(entity=w.a, type=call, subject="Appel", due_on=TODAY, lead=ld)
    activity_flow.run(act, "done", actor=w.manager, data={"outcome": "Intéressé"})
    ld.refresh_from_db()
    assert ld.status == "contacted" and ld.last_activity_at is not None


def test_rg18_sequence(w, django_capture_on_commit_callbacks):
    ld = lead(w)
    seq = Sequence.objects.get(entity=w.a, code="relance3")
    e = s.enroll(ld, w.manager, {"sequence_id": seq.pk})
    with pytest.raises(ValidationError):
        s.enroll(ld, w.manager, {"sequence_id": seq.pk})
    first = Activity.objects.get(enrollment=e)
    with django_capture_on_commit_callbacks(execute=True):
        activity_flow.run(first, "done", actor=w.manager)
    e.refresh_from_db()
    assert e.current_step == 2
    second = Activity.objects.get(enrollment=e, status="planned")
    assert second.due_on == TODAY + dt.timedelta(days=2) and "Bonjour" in second.note
    with django_capture_on_commit_callbacks(execute=True):
        activity_flow.run(second, "done", actor=w.manager, data={"replied": True})
    e.refresh_from_db()
    assert e.status == "finished"


# ── Capture forms ─────────────────────────────────────────────────────────────────────────────


def test_rg19_capture_form_public_endpoint(w):
    form = CaptureForm.objects.create(entity=w.a, code="contact", name="Contact site", team=w.team,
                                      allowed_origins=["www.acme.cm"])
    c = Client()
    ok = c.post(f"/api/v1/crm/capture/{form.token}", {"contact_name": "Awa", "email": "awa@client.cm",
                                                     "consent": "1"}, HTTP_ORIGIN="https://www.acme.cm")
    assert ok.status_code == 200
    created = Lead.objects.get(entity=w.a, email="awa@client.cm")
    assert created.consent and created.team == w.team and created.owner in (w.rep1, w.rep2)
    bad = c.post(f"/api/v1/crm/capture/{form.token}", {"email": "x@y.cm"}, HTTP_ORIGIN="https://evil.com")
    assert bad.status_code == 400
    trap = c.post(f"/api/v1/crm/capture/{form.token}", {"email": "bot@y.cm", "website_url": "x"},
                  HTTP_ORIGIN="https://www.acme.cm")
    assert trap.status_code == 200 and not Lead.objects.filter(email="bot@y.cm").exists()
    assert FormSubmission.objects.filter(form=form, rejected="honeypot").exists()


def test_rg19_rate_limit(w):
    set_setting("crm", "capture.max_per_ip_hour", 1, actor=UserFactory(is_superuser=True), target_id=w.a.pk)
    form = CaptureForm.objects.create(entity=w.a, code="f", name="F")
    s.submit_form(token=form.token, data={"email": "a@a.cm"}, ip="1.2.3.4")
    sub = s.submit_form(token=form.token, data={"email": "b@b.cm"}, ip="1.2.3.4")
    assert sub.rejected == "rate_limit"


# ── API, board and reports ────────────────────────────────────────────────────────────────────


def test_api_board_reports_and_move(w):
    o = opp(w)
    board = w.api.get(f"/api/v1/crm/board?entity={w.a.id}").json()
    assert board["stages"][0]["cards"][0]["id"] == o.pk
    r = w.api.post(f"/api/v1/crm/opportunities/{o.pk}/move-stage", {"stage_id": w.stages["proposal"].pk},
                   format="json")
    assert r.status_code == 200, r.content
    funnel = w.api.get(f"/api/v1/crm/reports/funnel?entity={w.a.id}").json()["data"]
    assert funnel[0]["reached"] == 1 and funnel[0]["conversion"] == 0.0
    assert len(w.api.get(f"/api/v1/crm/reports/forecast?entity={w.a.id}").json()["data"]) == 6
    assert w.api_nobody.get(f"/api/v1/crm/board?entity={w.a.id}").status_code == 403


def test_api_create_lead_scores_and_assigns(w):
    r = w.api.post("/api/v1/crm/leads", {"entity_id": w.a.id, "title": "Demande", "email": "n@new.cm",
                                         "company_name": "New SA"}, format="json")
    assert r.status_code == 201, r.content
    data = r.json()
    assert data["number"].startswith("PI-") and data["score"] == 25 and data["owner_id"] == w.rep1.id


def test_embed_code(w):
    form = CaptureForm.objects.create(entity=w.a, code="f", name="F")
    out = s.embed_code(form, w.manager, {})
    assert form.token in out["html"] and 'name="website_url"' in out["html"]
