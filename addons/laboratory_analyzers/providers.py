"""`demo` lets the screen play a run on the analyser; `live` leaves the writing to the real analysers (HTTP from
their middleware, or MLLP). No key: each analyser has its own private token."""
from __future__ import annotations

from addons.connectors.services import Provider


class Demo(Provider):
    code, label, demo = "demo", "Démonstration (automate simulé)", True


class Live(Provider):
    code, label = "live", "Automates du laboratoire (HL7, ASTM)"

    def ping(self, entity_id: int) -> str:
        from .models import Analyzer
        a = Analyzer.objects.filter(entity_id=entity_id, active=True).exclude(last_seen=None).order_by("-last_seen")
        if not a:
            return "Aucun automate n'a encore envoyé de message."
        return f"{a.count()} automate(s) connecté(s) ; dernier message de {a[0].name}."


PROVIDERS = {"demo": Demo(), "live": Live()}
