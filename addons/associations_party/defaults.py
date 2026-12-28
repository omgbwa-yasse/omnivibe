from omni.vertical import seed

from .models import RepresentationLevel


def install(entity) -> int:
    return seed(RepresentationLevel, entity, [
        {"code": "national", "name": "Comité national", "order": 10},
        {"code": "regional", "name": "Comité régional", "order": 20},
        {"code": "departmental", "name": "Comité départemental", "order": 30},
        {"code": "municipal", "name": "Comité municipal", "order": 40},
        {"code": "district", "name": "Comité de district", "order": 50},
        {"code": "base", "name": "Comité de base", "order": 60},
        {"code": "cell", "name": "Cellule", "order": 70},
    ], key="code")
