"""Module 143 Formulaires: building, publishing, public answers, anti-spam, conditions, retention."""

import datetime as dt

import pytest
from django.core.exceptions import ValidationError
from django.test import Client
from django.utils import timezone

from modules.forms import services as s
from modules.forms.models import Form, FormField, Submission
from modules.forms.workflows import form_flow, submission_flow
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, world


@pytest.fixture
def w(db):
    w = world("forms")
    w.form = Form.objects.create(entity=w.a, code="contact-test", name="Contact", ask_consent=True)
    for i, (key, kind, req, opts, cond) in enumerate(
        [
            ("nom", "text", True, [], {}),
            ("email", "email", True, [], {}),
            ("sujet", "select", True, ["Info", "Devis"], {}),
            ("budget", "decimal", True, [], {"field": "sujet", "equals": "Devis"}),
            ("note", "rating", False, [], {}),
        ]
    ):
        FormField.objects.create(
            entity=w.a,
            form=w.form,
            order=i,
            key=key,
            label=key.title(),
            kind=kind,
            required=req,
            options=opts,
            visible_if=cond,
            maps_to=key if key in ("email",) else "",
        )
    return w


def test_contract_defaults(w):
    assert_contract("forms")
    assert_defaults_idempotent("forms", w.a)
    assert Form.objects.filter(entity=w.a, code="contact").exists()


def test_f02_rg01_publish_needs_a_field(w, django_capture_on_commit_callbacks):
    empty = Form.objects.create(entity=w.a, code="vide", name="Vide")
    with pytest.raises(ValidationError, match="RG01"):
        form_flow.run(empty, "publish", actor=w.manager)
    f = form_flow.run(w.form, "publish", actor=w.manager)
    assert f.status == "published" and f.published_at


def test_f04_rg04_conditions_and_types(w, django_capture_on_commit_callbacks):
    form_flow.run(w.form, "publish", actor=w.manager)
    w.form.refresh_from_db()
    base = {"nom": "Awa", "email": "awa@example.org", "_consent": "1"}
    sub = s.submit(form=w.form, data={**base, "sujet": "Info", "budget": "abc"}, ip="10.0.0.1")
    assert "budget" not in sub.data and sub.number.startswith("REP-")  # hidden field ignored
    with pytest.raises(ValidationError) as e:
        s.submit(form=w.form, data={**base, "sujet": "Devis"}, ip="10.0.0.2")
    assert "budget" in e.value.message_dict
    with pytest.raises(ValidationError) as e:
        s.submit(form=w.form, data={**base, "email": "pas-un-mail", "sujet": "Autre", "note": "9"}, ip="10.0.0.3")
    assert {"email", "sujet", "note"} <= set(e.value.message_dict)
    with pytest.raises(ValidationError, match="RG05"):
        s.submit(form=w.form, data={"nom": "A", "email": "a@b.cd", "sujet": "Info"}, ip="10.0.0.4")
    w.form.refresh_from_db()
    assert w.form.submissions_count == 1


def test_rg03_honeypot_and_rate_limit(w, django_capture_on_commit_callbacks):
    form_flow.run(w.form, "publish", actor=w.manager)
    spam = s.submit(form=w.form, data={"_hp": "x"}, ip="10.0.0.9")
    assert spam.status == "spam" and not spam.number and spam.ip_hash and "10.0.0.9" not in spam.ip_hash
    ok = {"nom": "A", "email": "a@b.cd", "sujet": "Info", "_consent": "1"}
    for _ in range(9):
        s.submit(form=w.form, data=ok, ip="10.0.0.9")
    with pytest.raises(ValidationError, match="RG03"):
        s.submit(form=w.form, data=ok, ip="10.0.0.9")


def test_rg02_closed_and_max(w, django_capture_on_commit_callbacks):
    form_flow.run(w.form, "publish", actor=w.manager)
    Form.objects.filter(pk=w.form.pk).update(max_submissions=1)
    w.form.refresh_from_db()
    ok = {"nom": "A", "email": "a@b.cd", "sujet": "Info", "_consent": "1"}
    s.submit(form=w.form, data=ok, ip="1.1.1.1")
    with pytest.raises(ValidationError, match="RG02"):
        s.submit(form=w.form, data=ok, ip="1.1.1.2")


def test_public_page_and_json(w, django_capture_on_commit_callbacks):
    form_flow.run(w.form, "publish", actor=w.manager)
    c = Client()
    assert c.get(f"/api/v1/forms/public/{w.form.slug}").json()["fields"][0]["key"] == "nom"
    r = c.post(
        f"/api/v1/forms/public/{w.form.slug}/submit",
        {"nom": "<b>Bob</b>", "email": "bob@example.org", "sujet": "Info", "_consent": "1"},
        content_type="application/json",
    )
    assert r.status_code == 200 and r.json()["number"].startswith("REP-")
    html = c.get(f"/api/v1/f/{w.form.slug}").content.decode()
    assert 'name="_hp"' in html and "<script" not in html
    r = c.post(f"/api/v1/f/{w.form.slug}", {"nom": "X"})
    assert r.status_code == 422
    draft = Form.objects.create(entity=w.a, code="d", name="D")
    assert c.get(f"/api/v1/f/{draft.slug}").status_code == 404


def test_submission_queue_and_summary(w, django_capture_on_commit_callbacks):
    form_flow.run(w.form, "publish", actor=w.manager)
    sub = s.submit(
        form=w.form,
        data={"nom": "A", "email": "a@b.cd", "sujet": "Devis", "budget": "1500", "note": "4", "_consent": "1"},
        ip="2.2.2.2",
    )
    with pytest.raises(ValidationError):
        submission_flow.run(sub, "reject", actor=w.manager)
    sub = submission_flow.run(sub, "done", actor=w.manager)
    assert sub.status == "done"
    rep = s.summary(w.form)
    by = {f["key"]: f for f in rep["fields"]}
    assert rep["total"] == 1 and by["sujet"]["counts"]["Devis"] == 1 and by["note"]["average"] == "4.00"
    assert s.mapped(sub)["email"] == "a@b.cd"


def test_rg07_anonymize(w, django_capture_on_commit_callbacks):
    sub = s.submit(form=w.form, data={"nom": "A", "email": "a@b.cd", "sujet": "Info"}, source="manual")
    Submission.objects.filter(pk=sub.pk).update(created_at=timezone.now() - dt.timedelta(days=800))
    assert s.anonymize_expired(entity_id=w.a.pk) == 1
    sub.refresh_from_db()
    assert sub.data == {} and sub.email == "" and sub.anonymized_at


def test_isolation_and_duplicate(w):
    r = w.api_b.get("/api/v1/forms/forms")
    assert r.status_code == 200 and all(row["entity_id"] != w.a.id for row in r.json()["data"])
    assert any(row["id"] == w.form.id for row in w.api.get("/api/v1/forms/forms").json()["data"])
    out = s.duplicate(w.form, w.manager, {})
    copy = Form.objects.get(pk=out["id"])
    assert copy.status == "draft" and copy.fields.count() == 5 and copy.slug != w.form.slug
