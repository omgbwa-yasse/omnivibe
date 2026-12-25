# 121 Moteur de documents — traçabilité et contrôle qualité

| Activité | Service | Endpoint | Écran | Tests |
|----------|---------|----------|-------|-------|
| A01 Remplir | `fill`, `validate_body` | — | — | `test_a01_*` (2) |
| A02 Texte | `render_text`, `current` | — | — | `test_a02_*` |
| A03 PDF | `render_pdf`, `draw_letterhead`, `pdf.wrap` | `…/preview` | Aperçu | `test_a03_*`, `test_wrap_*`, `test_receipt_*` (116) |
| A04 Numéro légal | `legal_number` | — | — | `test_a04_*` |
| A05 En-tête | `save_letterhead` | `GET/PUT /documents/letterhead` | `/documents` | `test_a05_*`, `test_api_*` |
| A06 Adapter | `save_template` | `PUT /documents/templates/{code}` | `/documents/{code}` | `test_a06_*`, `test_api_*` |
| A07 Texte livré | `reset_template` | `DELETE /documents/templates/{code}` | `/documents/{code}` | `test_a02_*`, `test_api_*` |
| A08 Liste, aperçu | `registry.all_specs`, `preview` | `GET /documents/templates`, `POST …/preview` | `/documents`, aperçu du brouillon | `test_api_*` |
| C01 | `settings.letterhead_filled` | `/config/documents/status` | Configuration → Documents | `test_a05_*` |

## Contrôles (29/11/2026)

| Contrôle | Résultat |
|----------|----------|
| pytest (projet) | 378 réussis, 22 ignorés |
| ruff, mypy, `makemigrations --check`, `check-deps` | aucune erreur |
| tsc, ESLint, Prettier | aucune erreur |
| Essai réel | en-tête saisi, accusé de réception d'un courrier téléchargé depuis la fiche (en-tête, accents, mentions au pied), aperçu d'un brouillon, bordereau d'élimination avec en-tête, refus (403) pour un agent sans droit |

## Défaut évité pendant la construction

Le formulaire commun `ActionForm` envoie tout clic de bouton à son action : un bouton « Aperçu » classique aurait **enregistré** le brouillon. L'aperçu passe par un formulaire séparé ouvert dans un nouvel onglet.

## Points ouverts

1. Logo et mise en page riche : add-on `documents_html_pdf` (nécessite une bibliothèque de rendu).
2. Polices hors cp1252 (écritures non latines) : même add-on.
3. Modèles des notifications (module 5) et de l'Agenda (`calendar_*`) : à déclarer dans le moteur pour les rendre adaptables.
4. Parcours web Playwright de l'écran Documents : à ajouter.
