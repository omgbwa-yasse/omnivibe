"""Graphe de dépendances (équivalent de  /modules/graph.py, en plus strict)."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from .manifest import Manifest

MAX_DEPTH = 3  # profondeur visée, noyau non compris (section 9)


class DependencyError(Exception):
    pass


class ModuleState(StrEnum):
    AVAILABLE = "available"
    INSTALLED = "installed"
    CONFIGURED = "configured"


@dataclass
class InstallPlan:
    target: str
    to_install: list[str] = field(default_factory=list)    # ordre d'installation
    to_configure: list[str] = field(default_factory=list)  # modules « requis configurés »
    blocked_by: list[str] = field(default_factory=list)    # incompatibilités

    @property
    def ok(self) -> bool:
        return not self.blocked_by


class Graph:
    def __init__(self, manifests: dict[str, Manifest]):
        self.manifests = manifests
        self._check_unknown()

    def _check_unknown(self) -> None:
        for m in self.manifests.values():
            for dep in m.all_requires:
                if dep not in self.manifests:
                    raise DependencyError(f"{m.name} requiert « {dep} », introuvable")

    def deps(self, name: str) -> tuple[str, ...]:
        return self.manifests[name].all_requires

    def closure(self, name: str) -> list[str]:
        """Toutes les dépendances de `name`, en ordre d'installation (dépendances d'abord)."""
        order: list[str] = []
        visiting: list[str] = []

        def visit(n: str) -> None:
            if n in order:
                return
            if n in visiting:
                cycle = " → ".join(visiting[visiting.index(n):] + [n])
                raise DependencyError(f"Cycle de dépendances : {cycle}")
            visiting.append(n)
            for d in self.deps(n):
                visit(d)
            visiting.pop()
            order.append(n)

        visit(name)
        return order

    def depth(self, name: str) -> int:
        """Profondeur de la chaîne hors noyau (le noyau compte pour 0)."""
        m = self.manifests[name]
        if m.is_core:
            return 0
        sub = [self.depth(d) for d in self.deps(name)]
        return 1 + max(sub, default=0)

    def load_order(self) -> list[str]:
        order: list[str] = []
        for name in sorted(self.manifests, key=lambda n: (not self.manifests[n].is_core, n)):
            for n in self.closure(name):
                if n not in order:
                    order.append(n)
        return order

    def dependents(self, name: str) -> set[str]:
        return {n for n, m in self.manifests.items() if name in m.all_requires}

    def plan_install(self, name: str, states: dict[str, ModuleState]) -> InstallPlan:
        plan = InstallPlan(target=name)
        for n in self.closure(name):
            if states.get(n, ModuleState.AVAILABLE) == ModuleState.AVAILABLE:
                plan.to_install.append(n)
        wanted = set(plan.to_install) | {n for n, s in states.items() if s != ModuleState.AVAILABLE}
        for n in self.closure(name):
            for c in self.manifests[n].requires_configured:
                if states.get(c) != ModuleState.CONFIGURED and c not in plan.to_configure:
                    plan.to_configure.append(c)
            for inc in self.manifests[n].incompatible_with:
                if inc in wanted:
                    plan.blocked_by.append(f"{n} est incompatible avec {inc}")
        return plan

    def can_uninstall(self, name: str, states: dict[str, ModuleState]) -> list[str]:
        """Renvoie les éléments actifs qui empêchent la désinstallation (vide = possible)."""
        if self.manifests[name].is_core:
            return ["noyau"]
        return sorted(
            d for d in self.dependents(name)
            if states.get(d, ModuleState.AVAILABLE) != ModuleState.AVAILABLE
        )

    def check(self) -> list[str]:
        """Contrôle CI : cycles et profondeur maximale."""
        problems = []
        for name in sorted(self.manifests):
            try:
                self.closure(name)
            except DependencyError as e:
                problems.append(str(e))
                continue
            if self.manifests[name].kind == "module" and self.depth(name) > MAX_DEPTH + 1:
                problems.append(
                    f"{name} : profondeur {self.depth(name) - 1} > {MAX_DEPTH} (hors noyau)"
                )
        return problems
