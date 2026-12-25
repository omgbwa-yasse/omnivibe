# 24 Marketing (`modules/marketing`) — v0.1.0

Campagnes email, SMS et WhatsApp vers des listes (avec consentement daté) et des segments dynamiques (contacts ou pistes du CRM), validation à quatre yeux, programmation, test A/B, suivi des ouvertures et des clics, désinscription en un clic, liste d'exclusion, pistes créées au clic, coûts et ROI rapporté aux affaires gagnées du CRM, calendrier de contenu de tous les canaux (réseaux sociaux, blog, presse, radio…). Benchmark :   .

- Requiert : 9 Contacts, 142 CRM. Facultatif : add-on SMS et WhatsApp, 140 IA, 73 Communication.
- Écrans : `/apps/marketing`, `/marketing/calendar`.
- Liens publics : `marketing/t/o/<jeton>.gif`, `marketing/t/c/<jeton>/<lien>`, `marketing/u/<jeton>`.
- Tâche : `python manage.py marketing_send` (toutes les 5 minutes).
- Tests : `python -m pytest modules/marketing --nomigrations` (18 tests).
