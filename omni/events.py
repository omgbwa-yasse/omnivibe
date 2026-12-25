"""Bus d'événements métier (section 16).

Les modules ne s'appellent jamais directement : ils publient `facture.validée`,
`stock.sous_seuil`… et les add-ons, workflows, MCP et agents s'y abonnent.
Chaque module déclare dans son manifeste les événements qu'il émet (`events.emits`) ;
publier un événement non déclaré est une erreur, ce qui garde le catalogue à jour.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable

Handler = Callable[[str, dict], None]


class UndeclaredEvent(LookupError):
    pass


class EventBus:
    def __init__(self) -> None:
        self._declared: dict[str, str] = {}          # événement -> module émetteur
        self._handlers: dict[str, list[Handler]] = defaultdict(list)
        self._all: list[Handler] = []                 # every event (webhooks, journal…)

    def declare(self, module: str, events: list[str]) -> None:
        for e in events:
            owner = self._declared.setdefault(e, module)
            if owner != module:
                raise ValueError(f"« {e} » est déjà émis par {owner}")

    def subscribe(self, event: str, handler: Handler) -> None:
        self._handlers[event].append(handler)

    def subscribe_all(self, handler: Handler) -> None:
        if handler not in self._all:
            self._all.append(handler)

    def publish(self, event: str, payload: dict) -> int:
        if event not in self._declared:
            raise UndeclaredEvent(f"Événement non déclaré : {event}")
        for h in self._handlers[event]:
            h(event, payload)
        for h in self._all:
            h(event, payload)
        return len(self._handlers[event]) + len(self._all)

    @property
    def catalog(self) -> dict[str, str]:
        return dict(self._declared)


bus = EventBus()
