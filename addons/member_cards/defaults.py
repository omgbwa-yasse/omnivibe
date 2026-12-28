from omni.vertical import seed

from .models import CardTemplate


def install(entity) -> int:
    return seed(CardTemplate, entity, [
        {"code": "eglise", "name": "Carte de membre d'église", "source": "church", "primary_color": "#7c2d12",
         "accent_color": "#d97706", "back_text": "Cette carte est personnelle.\nEn cas de perte, prévenir le secrétariat."},
        {"code": "association", "name": "Carte d'adhérent", "source": "associations", "primary_color": "#1d4ed8",
         "back_text": "Carte personnelle d'adhérent.\nPrésentez-la aux réunions et assemblées."},
        {"code": "club", "name": "Carte de membre du club", "source": "memberships", "primary_color": "#047857"},
        {"code": "badge", "name": "Badge du personnel", "source": "staff", "layout": "portrait",
         "primary_color": "#0f172a", "validity_months": 24},
        {"code": "visite", "name": "Carte de visite", "source": "business", "show_qr": False, "validity_months": 0,
         "primary_color": "#334155"},
    ])
