import pytest

from addons.tasks_kanban_dnd import services as s
from modules.tasks.tests.conftest import office  # noqa: F401
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_moves_use_native_transitions(office):  # noqa: F811
    a, b, c = office.make("A"), office.make("B"), office.make("C")
    a = s.move(a, "in_progress", office.chief)
    assert a.status == "in_progress"
    with pytest.raises(RuleError):
        s.move(a, "todo", office.chief)
    a = s.move(a, "done", office.chief)
    a = s.move(a, "in_progress", office.chief)                # done → reopen + start
    assert a.status == "in_progress"
    s.move(c, "todo", office.chief, after=b)                   # c before b
    cols = {col["key"]: [x["title"] for x in col["cards"]] for col in s.board(office.chief, office.hall.id)["columns"]}
    assert cols["in_progress"] == ["A"] and cols["todo"].index("C") < cols["todo"].index("B")
