# Changelog — 122 Recherche globale

## [0.2.0] — 2026-12-23

### Ajouté
- Recherche automatique pour toutes les applications métier et sectorielles (`omni/search_generic.py`) : 86 applications au lieu de 16. Elle porte sur les champs texte affichés, en respectant les droits de consultation. Les applications désinstallées ne sont pas interrogées et les champs sensibles sont exclus (mots de passe, données de santé, salaires…).
- La barre du haut suit l'application ouverte (« Rechercher dans Garage… »). Depuis l'accueil, elle cherche partout.
- La page de résultats affiche une pastille « Dans : Garage ✕ » qui élargit la recherche à toutes les applications. Les noms d'applications sont en français.
- Tests : `tests/test_search_generic.py`.

## [0.1.0] — 2026-11-29

### Ajouté
- Registre de recherche dans le noyau (`omni/search.py`) et API `GET /api/v1/search`.
- Recherche des modules 9, 10, 12, 14 et 116, filtrée par leurs droits ; champs masqués jamais cherchés.
- Barre de recherche dans la barre du haut, page `/search` regroupée par module.