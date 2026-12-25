from pathlib import Path

import pytest

from omni.events import EventBus, UndeclaredEvent
from omni.registry import DependencyError, Graph, ManifestError, ModuleState, discover, parse_manifest

ROOT = Path(__file__).resolve().parent.parent


def m(name, kind="module", requires=(), configured=(), **kw):
    return parse_manifest({"name": name, "kind": kind, "version": "1.0",
                           "requires": {"modules": list(requires), "configured": list(configured)}, **kw})


def g(*ms):
    return Graph({x.name: x for x in ms})


def test_repository_manifests_are_valid():
    graph = Graph(discover(ROOT / "modules", ROOT / "addons", ROOT / "country_packs"))
    assert graph.check() == []
    order = graph.load_order()
    assert order.index("contacts") < order.index("sales")
    assert order.index("users") < order.index("api")


def test_cycle_detected():
    with pytest.raises(DependencyError, match="Cycle"):
        g(m("a", requires=["b"]), m("b", requires=["a"])).closure("a")


def test_unknown_dependency():
    with pytest.raises(DependencyError, match="introuvable"):
        g(m("a", requires=["x"]))


def test_depth_excludes_core():
    graph = g(m("core1", kind="core"), m("a", requires=["core1"]), m("b", requires=["a"]),
              m("c", requires=["b"]), m("d", requires=["c"]), m("e", requires=["d"]))
    assert graph.depth("c") == 3
    assert any("e" in p for p in graph.check())


def test_install_plan_orders_and_flags_configuration():
    graph = g(m("archives"), m("signature", kind="addon", parent="archives", configured=["archives"]))
    plan = graph.plan_install("signature", {})
    assert plan.to_install == ["archives", "signature"]
    assert plan.to_configure == ["archives"]


def test_incompatibility_blocks():
    graph = g(m("payroll_a", incompatible_with=["payroll_b"]), m("payroll_b"))
    assert not graph.plan_install("payroll_a", {"payroll_b": ModuleState.INSTALLED}).ok


def test_uninstall_refused_when_dependent_active():
    graph = g(m("stock"), m("pos", requires=["stock"]))
    assert graph.can_uninstall("stock", {"stock": ModuleState.INSTALLED, "pos": ModuleState.INSTALLED}) == ["pos"]
    assert graph.can_uninstall("stock", {"stock": ModuleState.INSTALLED}) == []


def test_mandatory_addon_must_be_community():
    with pytest.raises(ManifestError, match="community"):
        parse_manifest({"name": "x", "kind": "addon", "parent": "sales", "version": "1",
                        "status": "mandatory", "edition": "cloud"})


def test_conditional_needs_condition():
    with pytest.raises(ManifestError, match="becomes_mandatory_when"):
        parse_manifest({"name": "x", "kind": "addon", "parent": "sales", "version": "1", "status": "conditional"})


def test_event_bus_rejects_undeclared():
    bus = EventBus()
    bus.declare("sales", ["invoice.posted"])
    seen = []
    bus.subscribe("invoice.posted", lambda e, p: seen.append(p))
    assert bus.publish("invoice.posted", {"id": 1}) == 1 and seen == [{"id": 1}]
    with pytest.raises(UndeclaredEvent):
        bus.publish("stock.below_threshold", {})
