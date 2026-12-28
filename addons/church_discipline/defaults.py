from omni.vertical import seed

from .models import Measure


def install(entity) -> int:
    return seed(Measure, entity, [
        {"code": "avertissement", "name": "Avertissement fraternel"},
        {"code": "suspension-ministere", "name": "Suspension de ministère", "needs_end": True},
        {"code": "suspension-cene", "name": "Suspension de la sainte cène", "needs_end": True},
        {"code": "exclusion", "name": "Exclusion de la communauté"},
        {"code": "sans-suite", "name": "Classement sans mesure"},
    ])
