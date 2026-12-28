from omni.vertical import seed

from .models import SchoolClass


def install(entity) -> int:
    return seed(SchoolClass, entity, [
        {"code": "agneaux", "name": "Petits agneaux", "min_age": 3, "max_age": 5},
        {"code": "brebis", "name": "Brebis", "min_age": 6, "max_age": 8},
        {"code": "lions", "name": "Lionceaux de Juda", "min_age": 9, "max_age": 11},
        {"code": "ados", "name": "Préados", "min_age": 12, "max_age": 14},
    ], key="code")
