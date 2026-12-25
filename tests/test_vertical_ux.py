"""Generic screens (UX lot 1): search on every text field, column sort, record history and notes."""
import pytest

from omni.vertical_testing import client, world

pytestmark = pytest.mark.django_db
EP = "/api/v1/microfinance/branches"


@pytest.fixture
def w():
    return world("microfinance")


def make(c, w, code, name, address=""):
    r = c.post(EP, {"entity_id": w.a.id, "code": code, "name": name, "address": address}, format="json")
    assert r.status_code == 201, r.content
    return r.json()["id"]


def test_search_spans_text_fields_and_sort(w):
    c = client(w.manager)
    make(c, w, "DLA", "Agence Akwa", "Rue Joss")
    make(c, w, "YDE", "Agence Mvan", "Boulevard Joss")
    make(c, w, "BFN", "Agence Bafang", "Marché")
    assert c.get(EP, {"entity": w.a.id, "q": "joss"}).json()["total"] == 2          # matched in the address
    assert c.get(EP, {"entity": w.a.id, "q": "bfn"}).json()["total"] == 1           # matched in the code
    names = [r["name"] for r in c.get(EP, {"entity": w.a.id, "ordering": "name"}).json()["data"]]
    assert names == sorted(names)
    assert c.get(EP, {"entity": w.a.id, "ordering": "nope"}).status_code == 400


def test_history_records_create_update_and_notes(w):
    c = client(w.manager)
    pk = make(c, w, "DLA", "Agence Akwa")
    assert c.patch(f"{EP}/{pk}", {"name": "Agence Akwa Nord"}, format="json").status_code == 200
    assert c.post(f"{EP}/{pk}/history", {"text": "Visite du superviseur"}, format="json").status_code == 200
    assert c.post(f"{EP}/{pk}/history", {"text": " "}, format="json").status_code == 400
    rows = c.get(f"{EP}/{pk}/history").json()["data"]
    assert [r["action"] for r in rows] == ["note", "update", "create"]
    assert rows[1]["data"]["changes"]["name"] == ["Agence Akwa", "Agence Akwa Nord"]
    outsider = client(w.outsider) if hasattr(w, "outsider") else None
    if outsider:
        assert outsider.get(f"{EP}/{pk}/history").status_code == 404


def test_schema_flags_searchable_and_sortable(w):
    s = client(w.manager).get("/api/v1/microfinance/_schema").json()
    br = next(r for r in s["resources"] if r["endpoint"] == "microfinance/branches")
    f = {x["name"]: x for x in br["fields"]}
    assert f["name"]["searchable"] and f["name"]["sortable"] and not f["opened_on"]["searchable"]


def test_dashboard_links_and_kanban_moves(w):
    c = client(w.manager)
    board = c.get("/api/v1/microfinance/_dashboard", {"entity": w.a.id}).json()
    links = {k["key"]: k["link"] for k in board["kpis"]}
    assert links["members"] == "members?state=active"
    s = c.get("/api/v1/microfinance/_schema").json()
    loans = next(r for r in s["resources"] if r["endpoint"] == "microfinance/loans")
    moves = [a for a in loans["actions"] if a.get("target")]
    assert moves and all(a["sources"] for a in moves)
