from omni.vertical import seed

from .models import CashCategory


def install(entity) -> int:
    return seed(
        CashCategory,
        entity,
        [
            {"code": c, "name": n, "kind": k}
            for c, n, k in [
                ("cotisations", "Cotisations des membres", "receipt"),
                ("dons", "Dons et quêtes", "receipt"),
                ("subventions", "Subventions reçues", "receipt"),
                ("activites", "Recettes d'activités", "receipt"),
                ("autres-r", "Autres recettes", "receipt"),
                ("achats", "Achats et fournitures", "payment"),
                ("loyer", "Loyer et charges", "payment"),
                ("salaires", "Salaires et indemnités", "payment"),
                ("transport", "Transport et missions", "payment"),
                ("aides", "Aides aux bénéficiaires", "payment"),
                ("banque", "Frais bancaires", "payment"),
                ("autres-p", "Autres dépenses", "payment"),
            ]
        ],
    )
