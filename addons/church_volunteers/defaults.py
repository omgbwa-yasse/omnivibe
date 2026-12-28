from omni.vertical import seed

from .models import Position


def install(entity) -> int:
    return seed(Position, entity, [
        {"code": c, "name": n, "needed": k} for c, n, k in [
            ("accueil", "Accueil et protocole", 4), ("louange", "Conducteur de louange", 1),
            ("son", "Sonorisation", 1), ("projection", "Projection", 1), ("interprete", "Interprète", 1),
            ("ordre", "Service d'ordre et parking", 2), ("offrande", "Collecte des offrandes", 4),
        ]
    ])
