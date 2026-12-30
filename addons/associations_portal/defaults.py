from omni.vertical import seed

from .models import Area, PortalProfile


def install(entity) -> int:
    return seed(PortalProfile, entity, [
        {"code": "gestionnaire", "name": "Gestionnaire", "can_delegate": True, **{a: True for a in Area.values}},
        {"code": "secretaire", "name": "Secrétaire", "members": True, "governance": True, "documents": True},
        {"code": "tresorier", "name": "Trésorier", "finances": True},
        {"code": "animateur", "name": "Animateur", "life": True},
        {"code": "entraide", "name": "Responsable de l'entraide", "solidarity": True},
    ])
