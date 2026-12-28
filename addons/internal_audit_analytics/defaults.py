from decimal import Decimal

from omni.vertical import seed

from .models import AnalyticTest


def install(entity) -> int:
    D = Decimal
    return seed(
        AnalyticTest,
        entity,
        [
            {"code": "doublons", "name": "Doublons possibles", "kind": "duplicates", "days": 30, "severity": "high"},
            {
                "code": "fractionnement",
                "name": "Paiements fractionnés",
                "kind": "split",
                "threshold": D("500000"),
                "days": 7,
                "count": 2,
                "severity": "high",
            },
            {"code": "hors-periode", "name": "Écritures saisies tardivement", "kind": "out_of_period", "days": 30},
            {"code": "week-end", "name": "Écritures du week-end", "kind": "weekend", "severity": "low"},
            {
                "code": "montants-ronds",
                "name": "Montants ronds",
                "kind": "round",
                "threshold": D("1000000"),
                "severity": "low",
            },
            {"code": "gros-montants", "name": "Montants élevés", "kind": "large", "threshold": D("10000000")},
            {
                "code": "comptes-rares",
                "name": "Comptes peu utilisés",
                "kind": "rare_account",
                "count": 2,
                "severity": "low",
            },
            {
                "code": "tresorerie-manuelle",
                "name": "Saisies manuelles en trésorerie",
                "kind": "manual_cash",
                "threshold": D("1000000"),
            },
            {"code": "benford", "name": "Loi de Benford", "kind": "benford"},
        ],
    )
