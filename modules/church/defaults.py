from omni.vertical import seed

from .models import Fund, GroupKind, IntegrationPath, IntegrationStep, SacramentType, ServiceType


def install(entity) -> int:
    n = seed(
        GroupKind,
        entity,
        [
            {"code": c, "name": nm}
            for c, nm in [
                ("cellule", "Cellule de maison"),
                ("chorale", "Chorale / louange"),
                ("jeunesse", "Jeunesse"),
                ("femmes", "Femmes"),
                ("hommes", "Hommes"),
                ("enfants", "École du dimanche"),
                ("intercession", "Intercession"),
                ("accueil", "Accueil / protocole"),
                ("diaconie", "Diaconie"),
            ]
        ],
    )
    n += seed(
        SacramentType,
        entity,
        [
            {"code": "bapteme", "name": "Baptême", "prefix": "BAP"},
            {"code": "dedicace", "name": "Présentation / dédicace", "prefix": "DED"},
            {"code": "communion", "name": "Première communion", "prefix": "COM"},
            {"code": "confirmation", "name": "Confirmation", "prefix": "CONF"},
            {"code": "mariage", "name": "Mariage", "prefix": "MAR", "once": False},
            {"code": "funerailles", "name": "Funérailles", "prefix": "FUN"},
            {"code": "consecration", "name": "Consécration / ordination", "prefix": "ORD", "once": False},
        ],
    )
    n += seed(
        ServiceType,
        entity,
        [
            {"code": c, "name": nm}
            for c, nm in [
                ("dominical", "Culte dominical"),
                ("priere", "Réunion de prière"),
                ("etude", "Étude biblique"),
                ("jeunesse", "Culte des jeunes"),
                ("special", "Culte spécial / veillée"),
            ]
        ],
    )
    n += seed(
        Fund,
        entity,
        [
            {"code": "dime", "name": "Dîme", "is_tithe": True},
            {"code": "offrande", "name": "Offrande"},
            {"code": "action-grace", "name": "Action de grâce"},
            {"code": "construction", "name": "Construction"},
            {"code": "mission", "name": "Mission et évangélisation"},
            {"code": "social", "name": "Œuvres sociales"},
        ],
    )
    n += seed(IntegrationPath, entity, [{"code": "nouveaux", "name": "Accueil des nouveaux", "is_default": True}])
    path = IntegrationPath.objects.get(entity_id=getattr(entity, "pk", entity), code="nouveaux")
    for order, (name, days) in enumerate([("Appel de bienvenue", 2), ("Visite à domicile", 10),
                                          ("Classe des nouveaux (4 séances)", 35), ("Rattachement à une cellule", 45),
                                          ("Préparation au baptême", 90)], 1):
        _step, made = IntegrationStep.objects.get_or_create(
            entity_id=path.entity_id, path=path, order=order, defaults={"name": name, "days_after": days})
        n += made
    return n
