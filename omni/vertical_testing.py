"""Test helpers of the vertical modules: a two-entity world, actors holding a module's rights,
an API client, and the contract tests every module runs (manifest ↔ code, defaults, isolation)."""
from __future__ import annotations

from decimal import Decimal
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace

import yaml
from django.apps import apps
from rest_framework.test import APIClient

from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder
from omni.vertical import EVENTS, REGISTRY


def module_perms(module: str) -> list[str]:
    """Every permission the module's resources and workflows check."""
    perms: set[str] = set()
    for r in REGISTRY.get(module, []):
        perms |= {r.perm("view"), r.perm("add"), r.perm("change")}
        if r.workflow:
            perms |= {f"{module}.{t.perm}" for t in r.workflow.transitions.values()}
        perms |= {f"{module}.{p}" for p in getattr(r, "action_perms", ())}
    perms.add(f"{module}.admin")
    return sorted(perms)


def module_events(module: str) -> list[str]:
    return sorted(EVENTS.get(module, set()))


PREREQ_PERMS = [f"{m}.{v}" for m in ("sales", "stock", "purchases", "contracts", "memberships", "pos")
                for v in ("view", "manage", "operate")]


def world(*modules: str, extra: tuple[str, ...] = ()) -> SimpleNamespace:
    """Entity A (with a manager holding every right of `modules`), entity B (outsider), a nobody."""
    a = EntityFactory(name="Entité A")
    b = EntityFactory(name="Entité B")
    ua, ub = UnitFactory(entity=a, name="Direction"), UnitFactory(entity=b, name="Direction")
    perms = [p for m in modules for p in module_perms(m)] + PREREQ_PERMS + list(extra)
    manager = holder(PositionFactory(unit=ua, title="Responsable"), *perms)
    outsider = holder(PositionFactory(unit=ub, title="Responsable B"), *perms)
    nobody = holder(PositionFactory(unit=ua, title="Stagiaire"))
    return SimpleNamespace(a=a, b=b, unit=ua, manager=manager, outsider=outsider, nobody=nobody,
                           api=client(manager), api_b=client(outsider), api_nobody=client(nobody))


def client(user) -> APIClient:
    """API client authenticated with a token (the module views use omni.api._auth)."""
    from rest_framework.authtoken.models import Token
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.get_or_create(user=user)[0].key}")
    return c


def manifest(module: str) -> dict:
    app = next(a for a in apps.get_app_configs() if getattr(a, "manifest", None) and a.manifest.name == module)
    return yaml.safe_load((Path(app.path) / "omni_manifest.yaml").read_text(encoding="utf-8"))


def assert_contract(module: str) -> None:
    """Manifest ↔ code: every permission and event used by the code is declared (étape 7)."""
    m = manifest(module)
    declared_events = set((m.get("events") or {}).get("emits") or [])
    missing = set(module_events(module)) - declared_events
    assert not missing, f"events not declared in the manifest: {missing}"
    declared = set()
    for obj in ((m.get("permissions") or {}).get("objects") or {}).values():
        declared |= {f"{module}.{a}" for a in (obj.get("actions") or {})}
    missing = set(module_perms(module)) - declared - {f"{module}.admin"}
    assert not missing, f"permissions not declared in the manifest: {missing}"
    assert_screens(module)
    assert_dashboard(module)


def assert_dashboard(module: str) -> None:
    """R codes: the module declares its indicators (dashboard.py) and they compute on an entity."""
    from omni.core.models import Entity

    from .vertical import DASHBOARDS, KPI_KINDS, screens_dashboard
    app = next(a for a in apps.get_app_configs() if getattr(a, "manifest", None) and a.manifest.name == module)
    import_module(f"{app.name}.dashboard")
    assert DASHBOARDS.get(module), "no indicator declared in dashboard.py"
    keys = [k.key for k in DASHBOARDS[module]]
    assert len(keys) == len(set(keys)), keys
    entity = Entity.objects.order_by("id").first()
    if entity is not None:
        data = screens_dashboard(module, entity.id)
        for k in data["kpis"]:
            assert k["kind"] in KPI_KINDS, k
            Decimal(k["value"])


def assert_screens(module: str) -> None:
    """Étape 9: the generic web screens (/apps/<module>) can render the module from its schema."""
    import re

    from .vertical import screens_describe
    data = screens_describe(module)
    assert data["resources"], "no resource for the screens"
    slugs = set()
    for r in data["resources"]:
        assert re.fullmatch(r"[a-z_]+/[a-z-]+", r["endpoint"]), r["endpoint"]   # frontend ENDPOINT rule
        assert r["slug"] not in slugs
        slugs.add(r["slug"])
        for a in r["actions"]:
            assert re.fullmatch(r"[a-z-]+", a["name"]), a["name"]              # frontend action rule
        for f in r["fields"]:
            assert f["type"] in {"text", "textarea", "email", "url", "integer", "decimal", "boolean", "date",
                                 "datetime", "time", "json", "choice", "relation"}, (r["slug"], f)


def assert_defaults_idempotent(module: str, entity) -> None:
    """T11: defaults are installed at entity creation; a second run creates nothing."""
    app = next(a for a in apps.get_app_configs() if getattr(a, "manifest", None) and a.manifest.name == module)
    defaults = import_module(f"{app.name}.defaults")
    assert defaults.install(entity) == 0


def assert_isolated(api_b, endpoint: str, pk) -> None:
    """T10: an outsider never reads, changes or acts on another entity's record."""
    assert api_b.get(f"/api/v1/{endpoint}/{pk}").status_code == 404
    assert api_b.patch(f"/api/v1/{endpoint}/{pk}", {}, format="json").status_code == 404


def product(entity, name: str = "Article", price: str = "1000", cost: str = "600", kind: str = "product", **kw):
    """A catalogue item (module 120) of `entity`."""
    from decimal import Decimal

    from modules.products.models import Product, UnitOfMeasure
    unit, _ = UnitOfMeasure.objects.get_or_create(entity=entity, code="u", defaults={"labels": {"fr": "Unité"}})
    n = Product.objects.filter(entity=entity).count() + 1
    return Product.objects.create(entity=entity, code=f"P{n:04d}", name=name, unit=unit, kind=kind,
                                  sale_price=Decimal(price), purchase_price=Decimal(cost) if cost else None,
                                  currency="XAF", **kw)


def stock_in(entity, prod, quantity, **kw):
    from modules.stock import services as stock
    return stock.move(entity=entity, product=prod, quantity=quantity, kind="receipt", **kw)
