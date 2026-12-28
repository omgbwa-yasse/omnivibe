from decimal import Decimal

from omni.vertical import seed

from .models import AidKind, AssociationType, MemberCategory, Office


def install(entity) -> int:
    n = seed(AssociationType, entity, [
        {"code": "professionnelle", "name": "Association professionnelle", "needs_profession": True,
         "companies_allowed": True},
        {"code": "ordre", "name": "Ordre professionnel / syndicat", "needs_profession": True},
        {"code": "hommes", "name": "Association des hommes"},
        {"code": "femmes", "name": "Association des femmes"},
        {"code": "jeunes", "name": "Association de jeunes"},
        {"code": "quartier", "name": "Association de quartier (CDQ)", "needs_area": True},
        {"code": "ressortissants", "name": "Association de ressortissants / originaires", "needs_origin": True},
        {"code": "internationale", "name": "Association internationale", "needs_country": True},
        {"code": "amicale", "name": "Amicale / anciens élèves"},
        {"code": "ong", "name": "ONG / association de développement", "companies_allowed": True},
        {"code": "parti", "name": "Parti politique", "is_party": True},
    ])
    n += seed(MemberCategory, entity, [
        {"code": "fondateur", "name": "Membre fondateur"},
        {"code": "actif", "name": "Membre actif"},
        {"code": "sympathisant", "name": "Sympathisant", "votes": False, "eligible": False},
        {"code": "honoraire", "name": "Membre d'honneur", "pays_dues": False, "eligible": False},
        {"code": "bienfaiteur", "name": "Membre bienfaiteur", "eligible": False},
        {"code": "militant", "name": "Militant (parti)"},
    ])
    n += seed(Office, entity, [
        {"code": "president", "name": "Président"},
        {"code": "vice-president", "name": "Vice-président", "unique_holder": False},
        {"code": "sg", "name": "Secrétaire général"},
        {"code": "tresorier", "name": "Trésorier"},
        {"code": "commissaire", "name": "Commissaire aux comptes", "unique_holder": False},
        {"code": "censeur", "name": "Censeur"},
        {"code": "conseiller", "name": "Conseiller", "unique_holder": False},
    ])
    n += seed(AidKind, entity, [
        {"code": "deces-membre", "name": "Décès du membre", "amount": Decimal("200000")},
        {"code": "deces-parent", "name": "Décès d'un parent proche", "amount": Decimal("50000"), "max_per_year": 2},
        {"code": "maladie", "name": "Maladie / hospitalisation", "amount": Decimal("30000"), "max_per_year": 2},
        {"code": "naissance", "name": "Naissance", "amount": Decimal("20000"), "max_per_year": 2},
        {"code": "mariage", "name": "Mariage", "amount": Decimal("50000")},
    ])
    return n
