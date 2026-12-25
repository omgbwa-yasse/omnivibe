from __future__ import annotations

import datetime as dt

from django.utils import timezone

from .conftest import api_as


def test_open_and_work_a_litigation(co):
    law = api_as(co.lawyer)
    r = law.post("/api/v1/legal/matters", {"entity_id": co.ent.id, "type_id": co.lit.id, "title": "Distrib c/ BDL",
                                           "claimed_amount": "900000", "risk": "possible",
                                           "jurisdiction_id": co.court.id}, format="json")
    assert r.status_code == 201, r.content
    url = f"/api/v1/legal/matters/{r.json()['id']}"
    assert "close" in r.json()["allowed_actions"]
    assert law.post(f"{url}/parties", {"contact_id": str(co.opponent.id), "role": "opponent"},
                    format="json").status_code == 201
    start = (timezone.now() + dt.timedelta(days=5)).replace(microsecond=0).isoformat()
    r = law.post(f"{url}/hearings", {"starts_at": start}, format="json")
    assert r.status_code == 201 and r.json()["hearings"][0]["jurisdiction"]
    hid = r.json()["hearings"][0]["id"]
    later = (timezone.now() + dt.timedelta(days=30)).replace(microsecond=0).isoformat()
    r = law.post(f"{url}/hearings/{hid}/postpone", {"new_start": later, "reason": "Renvoi"}, format="json")
    assert [h["status"] for h in r.json()["hearings"]] == ["postponed", "scheduled"]
    r = law.post(f"{url}/deadlines", {"title": "Conclusions", "due_on": (timezone.localdate()
                                                                         + dt.timedelta(days=9)).isoformat()},
                 format="json")
    did = r.json()["deadlines"][0]["id"]
    assert law.post(f"{url}/deadlines/{did}/done").json()["deadlines"][0]["status"] == "done"
    r = law.post(f"{url}/costs", {"kind": "fees", "amount": "150000", "supplier_id": str(co.counsel.id)},
                 format="json")
    cid = r.json()["costs"][0]["id"]
    assert law.post(f"{url}/costs/{cid}/paid").json()["costs"][0]["paid"] is True
    assert law.patch(url, {"risk": "probable"}, format="json").status_code == 422
    assert law.patch(url, {"risk": "probable", "provision_amount": "400000"}, format="json").json()["risk"] \
        == "probable"
    assert law.post(f"{url}/notes", {"text": "Appel du conseil adverse"}, format="json").status_code == 201
    hid2 = law.get(url).json()["hearings"][1]["id"]
    assert law.post(f"{url}/hearings/{hid2}/cancel", {"reason": "Transaction"}, format="json").status_code == 200
    r = law.post(f"{url}/close", {"outcome": "settled", "outcome_amount": "300000"}, format="json")
    assert r.status_code == 200 and r.json()["provision_amount"] == "0.00"
    assert len(law.get(f"{url}/history").json()) >= 5


def test_advice_masking_and_isolation(co):
    emp = api_as(co.employee)
    r = emp.post("/api/v1/legal/matters/advice", {"entity_id": co.ent.id, "title": "RGPD fichier clients",
                                                  "question": "Peut-on transférer le fichier ?"}, format="json")
    assert r.status_code == 201, r.content
    url = f"/api/v1/legal/matters/{r.json()['id']}"
    head = api_as(co.head)
    head.post(f"{url}/assign", {"owner_id": co.lawyer.pk}, format="json")
    law = api_as(co.lawyer)
    law.post(f"{url}/notes", {"text": "Note interne : risque CNIL", "internal": True}, format="json")
    law.patch(url, {"claimed_amount": "10"}, format="json")
    body = emp.get(url).json()
    assert body["inside"] is False and body["claimed_amount"] is None and body["parties"] == []
    assert all(not n["internal"] for n in body["notes"]) and emp.get(f"{url}/history").json() == []
    law.post(f"{url}/close", {"outcome": "advice_given", "advice": "Oui, avec clauses contractuelles types."},
             format="json")
    assert emp.get(url).json()["advice"].startswith("Oui")
    lst = emp.get(f"/api/v1/legal/matters?entity={co.ent.id}&scope=requested&state=all").json()
    assert lst["total"] == 1
    assert api_as(co.outsider).get(url).status_code == 404
    assert api_as(co.sales_lawyer).get(url).status_code == 404


def test_references_agenda_reports(co):
    m = co.matter()
    law = api_as(co.lawyer)
    url = f"/api/v1/legal/matters/{m.id}"
    law.post(f"{url}/deadlines", {"title": "Appel", "due_on": timezone.localdate().isoformat()}, format="json")
    refs = law.get(f"/api/v1/legal/references?entity={co.ent.id}").json()
    assert {t["code"] for t in refs["types"]} >= {"litigation", "advice"} and refs["rights"]["handle"]
    assert not api_as(co.employee).get(f"/api/v1/legal/references?entity={co.ent.id}").json()["rights"]["handle"]
    ag = law.get(f"/api/v1/legal/agenda?entity={co.ent.id}").json()
    assert ag["deadlines"][0]["title"] == "Appel"
    assert api_as(co.employee).get(f"/api/v1/legal/agenda?entity={co.ent.id}").json()["deadlines"] == []
    fin = api_as(co.finance)
    for code in ("portfolio", "exposure", "costs", "agenda", "outcomes"):
        assert fin.get(f"/api/v1/legal/reports/{code}?entity={co.ent.id}").status_code == 200
    assert law.get(f"/api/v1/legal/reports/exposure?entity={co.ent.id}").status_code == 403
