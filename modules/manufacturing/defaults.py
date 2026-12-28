from omni.vertical import seed

from .models import ControlPoint, DowntimeReason, ScrapReason, Workcenter


def install(entity) -> int:
    n = seed(Workcenter, entity, [{"code": "atelier", "name": "Atelier principal"}])
    n += seed(
        DowntimeReason,
        entity,
        [
            {"code": "panne", "name": "Panne machine"},
            {"code": "reglage", "name": "Réglage / changement de série"},
            {"code": "matiere", "name": "Manque de matière"},
            {"code": "energie", "name": "Coupure d'électricité"},
            {"code": "personnel", "name": "Absence de personnel"},
            {"code": "maintenance", "name": "Maintenance préventive", "planned": True},
            {"code": "pause", "name": "Pause planifiée", "planned": True},
        ],
    )
    n += seed(
        ScrapReason,
        entity,
        [
            {"code": "defaut", "name": "Défaut de fabrication"},
            {"code": "matiere", "name": "Matière non conforme"},
            {"code": "casse", "name": "Casse / manutention"},
            {"code": "reglage", "name": "Pièces de réglage"},
        ],
    )
    n += seed(
        ControlPoint,
        entity,
        [
            {"code": "reception", "name": "Contrôle à réception des matières"},
            {"code": "cuisson", "name": "Température de cuisson", "critical": True, "limits": "≥ 75 °C à cœur"},
            {"code": "refroidissement", "name": "Refroidissement", "critical": True, "limits": "< 10 °C en 2 h"},
            {"code": "poids", "name": "Poids / dimensions", "blocking": False},
            {"code": "emballage", "name": "Emballage et étiquetage", "blocking": False},
        ],
    )
    return n
