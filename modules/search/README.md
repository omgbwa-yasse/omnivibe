# 122 Recherche globale

Module du noyau : une seule barre de recherche (en haut de chaque écran) pour tous les modules activés. Chaque utilisateur ne trouve que ce qu'il a le droit de voir.

## Fonctionnement

- **Registre** dans le noyau (`omni/search.py`) : chaque module y inscrit sa recherche dans `AppConfig.ready()` (`register("contacts", provider)`). Le module 122 ne connaît aucun module : il fournit l'API et l'écran.
- **Droits** : chaque recherche part des sélecteurs de visibilité du module (`visible_mails`, `visible_tasks`…). Cloisonnement par entité et périmètre d'unité compris.
- **Champs masqués jamais cherchés** : sinon une correspondance trahirait leur contenu.
  - Courrier confidentiel : trouvé par son numéro ou la référence de l'expéditeur, jamais par son objet, sauf droit `view_confidential_mail`. Son objet est alors affiché comme « Courrier confidentiel ».
  - Document d'archive confidentiel : ignoré sans `view_confidential_document`.
  - Événement privé d'un collègue : jamais trouvé.
  - Contacts : le nom seulement ; jamais le courriel, le téléphone ni l'adresse.
- **Robustesse** : une recherche de module en erreur est journalisée et ignorée ; les autres résultats s'affichent.

| Module | Cherché dans |
|--------|--------------|
| 9 Contacts | nom |
| 116 Correspondances | numéro, référence de l'expéditeur, objet (si visible) |
| 12 Tâches | titre |
| 14 Archivage | titre (si visible) |
| 10 Agenda | titre (si visible) |

## API et écran

`GET /api/v1/search?q=…[&module=…&limit=1–50]` → `{query, modules, results: {module: [{module, type, id, title, subtitle, link}]}}` ; 2 caractères au moins. Écran `/search` : 5 résultats par module, « Tous les résultats » pour un module.

## Ajouter un module

Écrire `search.py` avec `provider(*, user, query, limit) -> list[Hit]` à partir des sélecteurs du module, puis l'inscrire dans `ready()`. Ne jamais filtrer sur un champ que le serializer masque.

## Contrôles (29/11/2026)

- pytest (projet) : 383 tests réussis, 22 ignorés.
- Module : 5 tests : tous les modules, champs masqués, cloisonnement, module en erreur, API.
- ruff, mypy, `check-deps`, tsc, ESLint, Prettier : aucune erreur.
- Essai réel : « conseil », « eneo » et un numéro de courrier, avec le SG et le chef du service technique, qui ne voit que les courriers de son unité.

## Limites

- Recherche par « contient », sans tolérance aux fautes ni aux accents omis (« lumiere » ne trouve pas « lumière » sous SQLite). L'add-on `search_fulltext` (PostgreSQL) est prévu.
- Le contenu des fichiers d'archive n'est pas cherché ; il faut d'abord l'OCR (add-on).
- Pas de suggestions pendant la frappe.