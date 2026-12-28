"""Module 140 AI gateway: every module reached through its real views, with the user's rights; lean exchange."""
import pytest

from modules.ai_gateway import catalog as c
from modules.ai_gateway import services as g
from modules.ai_shell import ai_tools as shell_tools
from modules.ai_shell import engine
from modules.ai_shell import services as s
from modules.ai_shell.models import ModulePolicy, PendingCommand
from modules.tasks.models import Task
from omni import ai_tools
from omni.core.settings import set_setting
from omni.testing import PositionFactory, UnitFactory, UserFactory, holder
from omni.vertical_testing import client, world

pytestmark = pytest.mark.django_db
M = "ai_gateway"


@pytest.fixture
def w():
    w = world("ai_shell", M)
    task_perms = list(g.manifest_perms("tasks"))
    assert "tasks.add_task" in task_perms
    w.alice = holder(PositionFactory(unit=w.unit, title="Alice"), "ai_shell.use_console", f"{M}.view_coverage",
                     *task_perms)
    w.bob = holder(PositionFactory(unit=w.unit, title="Bob"), "ai_shell.use_console")
    w.carol = holder(PositionFactory(unit=UnitFactory(entity=w.b), title="Carol"), "ai_shell.use_console",
                     *task_perms)
    return w


def run(w, user, line, entity=None, **kw):
    return s.run(user=user, entity_id=(entity or w.a).pk, line=line, **kw)


def setp(w, module, key, value):
    set_setting(module, key, value, actor=UserFactory(is_superuser=True), target_id=w.a.pk)


# ── Discovery (RG01) ──────────────────────────────────────────────────────────────────────────
def test_catalog_reaches_modules_without_ai_code():
    resources, routes = c.catalog()
    names = {r.name for rs in resources.values() for r in rs}
    assert {"tasks/tasks", "archives/documents", "calendar/events", "bakery/recipes"} <= names
    assert not {"ai_shell", "ai_assistant", M} & (set(resources) | set(routes))
    tasks = next(r for r in resources["tasks"] if r.name == "tasks/tasks")
    assert "title" in tasks.writable and "assign" in tasks.actions and "assignee_id" in tasks.actions["assign"].params
    docs = next(r for r in resources["archives"] if r.name == "archives/documents")
    assert "destroy_files" in docs.actions and docs.actions["destroy_files"].params == ["reason"]
    recipes = next(r for r in resources["bakery"] if r.name == "bakery/recipes")
    assert recipes.kind == "resource" and recipes.filters is not None
    assert c.module_of_path("archives/plan/checklist") == "archives"


def test_help_follows_the_rights(w):
    def top(user):  # `tasks+2` = the module and its add-ons; `tasks*` = only its add-ons are open
        return [n.split("+")[0] for n in run(w, user, "help")["output"].splitlines()[1].split()]
    names = top(w.alice)
    assert "tasks" in names
    assert "tasks" not in top(w.bob)
    detail = run(w, w.alice, "help tasks/tasks")["output"]
    assert "new:" in detail and "title" in detail and "assign(" in detail


# ── Reading and writing through the module's own views (RG01, RG04) ───────────────────────────
def test_write_preview_confirm_on_a_drf_module(w):
    res = run(w, w.alice, 'new tasks/tasks title="Préparer le conseil" priority=high')
    assert res["status"] == "preview", res["output"]
    assert "Préparer le conseil" in res["output"] and not Task.objects.filter(title="Préparer le conseil").exists()
    done = s.decide(user=w.alice, pending=PendingCommand.objects.get(pk=res["pending_id"]), confirm=True)
    assert done["status"] == "ok", done["output"]
    task = Task.objects.get(title="Préparer le conseil")
    assert task.entity_id == w.a.pk and task.created_by_id == w.alice.pk
    assert f"ref: @tasks/tasks/{task.pk}" in done["output"]
    assert run(w, w.alice, "count tasks/tasks")["output"] == "1"
    got = run(w, w.alice, f"get tasks/tasks {task.pk} -f id,title,status")["output"]
    assert "title: Préparer le conseil" in got
    act = run(w, w.alice, f"do tasks/tasks {task.pk} complete")
    assert act["status"] == "preview", act["output"]
    s.decide(user=w.alice, pending=PendingCommand.objects.get(pk=act["pending_id"]), confirm=True)
    task.refresh_from_db()
    assert task.status == "done"


def test_rights_and_isolation_are_the_modules(w):
    refused = run(w, w.bob, 'new tasks/tasks title="Intrus"')
    assert refused["status"] == "error"
    assert not Task.objects.filter(title="Intrus").exists()
    run(w, w.alice, 'new tasks/tasks title="Dossier A"', confirmed=True)
    assert run(w, w.carol, "count tasks/tasks", entity=w.b)["output"] == "0"
    other = run(w, w.carol, "count tasks/tasks")                # entity A is not hers
    assert other["status"] == "error" or other["output"] == "0"


def test_policy_and_protected_fields(w):
    ModulePolicy.objects.update_or_create(entity=w.a, module="tasks", defaults={"access": "read"})
    assert "read only" in run(w, w.alice, 'new tasks/tasks title="x"')["output"]
    assert run(w, w.alice, "count tasks/tasks")["status"] == "ok"
    ModulePolicy.objects.filter(entity=w.a, module="tasks").update(access="write")
    assert "protected" in run(w, w.alice, 'set tasks/tasks 1 secret_note=x')["output"] \
        or "not writable" in run(w, w.alice, 'set tasks/tasks 1 secret_note=x')["output"]


def test_actions_with_outside_effects_are_not_simulated(w, monkeypatch):
    task = Task.objects.create(entity=w.a, title="Export", created_by=w.alice)
    setp(w, M, "no_dry_run", "*/complete")
    called = []
    monkeypatch.setattr(c, "call_path", lambda *a, **k: called.append(a) or (200, {}))
    res = run(w, w.alice, f"do tasks/tasks {task.pk} complete")
    assert res["status"] == "preview" and "not simulated" in res["output"] and not called
    assert g.simulable("tasks/1/start", w.a.pk) and not g.simulable("tasks/1/complete", w.a.pk)


def test_call_any_route(w):
    out = run(w, w.alice, "call GET tasks/tasks")
    assert out["status"] in ("ok", "error")
    assert "no route" in run(w, w.alice, "call GET nowhere/at/all")["output"]
    assert "not allowed" in run(w, w.alice, "call GET ai_shell/complete")["output"] \
        or "no route" in run(w, w.alice, "call GET ai_shell/complete")["output"]


def test_ids_may_be_uuids():
    cmd = engine.parse("get archives/documents f1a0dc95-3dbe-4fc3-924a-63f37adcaab3")
    assert cmd.pk == "f1a0dc95-3dbe-4fc3-924a-63f37adcaab3"
    assert engine.parse("get tasks/tasks 12").pk == 12


# ── Lean exchange with the model (RG06, RG07) ─────────────────────────────────────────────────
def test_batch_of_commands_in_one_call(w):
    out = shell_tools._omni(user=w.alice, entity_id=w.a.pk, command="count tasks/tasks\nhelp tasks")["output"]
    assert out.startswith("$ count tasks/tasks\n0") and "$ help tasks" in out
    assert "omni_write" in shell_tools._omni(user=w.alice, entity_id=w.a.pk,
                                             command='count tasks/tasks\nnew tasks/tasks title=x')["output"]


def test_history_is_shaped_and_rules_added(w):
    msgs = [{"role": "system", "content": "S"}, {"role": "user", "content": "q1"},
            {"role": "tool", "content": "x" * 2000}, {"role": "tool", "content": "y" * 2000},
            {"role": "tool", "content": "z" * 2000}, {"role": "assistant", "content": "a1"},
            {"role": "user", "content": "q2"}, {"role": "tool", "content": "w" * 2000}]
    out = ai_tools.shape_history(w.a.pk, msgs)
    assert len(out[2]["content"]) < 400 and "chars cut" in out[2]["content"]
    assert len(out[3]["content"]) == 2000 and len(out[4]["content"]) == 2000      # P02 = 2 kept
    assert len(out[7]["content"]) == 2000                                        # after the last question
    assert "@module/resource/id" in ai_tools.system_addendum(w.a.pk)
    setp(w, M, "system_rules", False)
    assert ai_tools.system_addendum(w.a.pk) == ""


def test_coverage_endpoint(w):
    r = client(w.alice).get(f"/api/v1/{M}/coverage", {"entity": w.a.pk}).json()
    by = {x["module"]: x for x in r["data"]}
    assert by["tasks"]["visible"] and by["archives"]["resources"] >= 2
    assert client(w.bob).get(f"/api/v1/{M}/coverage", {"entity": w.a.pk}).status_code == 403
