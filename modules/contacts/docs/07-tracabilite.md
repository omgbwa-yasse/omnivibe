# 9 Contacts — Étape 11 : traçabilité et contrôle qualité

## Matrice de traçabilité

Tests web (Playwright) : `tests/e2e/test_web_flow.py`.

| Activité | Service | Endpoint | Écran | Tests |
|----------|---------|----------|-------|-------|
| A01 Créer | `create_contact` | `POST /api/v1/contacts` | `/contacts/new` | `test_a01_*` (3), `test_api_create_duplicate_flow`, `test_api_validation_errors`, web `test_a01_a02_a03_*` |
| A02 Vérifier les doublons | `selectors.find_duplicates` (+ refus dans `create_contact`) | `GET /api/v1/contacts/duplicates`, `422 errors.duplicate_of` | `/contacts/new` (liste des fiches proches) | `test_a02_*` (4), `test_api_create_duplicate_flow`, web `test_a01_a02_a03_*` |
| A03 Modifier | `update_contact` | `PATCH /api/v1/contacts/{id}` | `/contacts/{id}/edit` | `test_a03_*` (6), web `test_a01_a02_a03_*` |
| A04 Archiver | `archive_contact` | `POST …/{id}/archive` | Fiche, panneau Actions | `test_a04_*` (2), `test_api_archive_restore_merge_history`, web `test_a06_*` |
| A05 Réactiver | `restore_contact` | `POST …/{id}/restore` | Fiche, panneau Actions | `test_a04_archive_and_a05_restore`, `test_forbidden_restore`, web `test_a06_*` |
| A06 Fusionner | `merge_contacts` | `POST …/{id}/merge` | Fiche, « Fusionner une autre fiche » | `test_a06_*` (5), `test_contact_merge_moves_the_mail_to_the_kept_contact` (module 116), web `test_a06_*` |
| A07 Rechercher, filtrer | `selectors.visible_contacts`, `filter_contacts` | `GET /api/v1/contacts?q=&kind=&state=&tag=` | `/contacts` | `test_api_list_filters`, `test_api_list_has_no_n_plus_1`, `test_isolation_between_entities` |
| A08 Consulter | `selectors.allowed_actions`, `can_see_personal`, `core.audit.history` | `GET …/{id}`, `GET …/{id}/history` | `/contacts/{id}` | `test_allowed_actions`, `test_personal_data_*` (3), web `test_personal_data_masked_for_the_mayor` |

Transitions interdites de `05-etats.md` : 8 cas dans `test_forbidden_on_inactive`, 2 dans `test_forbidden_restore`, 3 dans `test_a06_merge_rules`, 4 champs verrouillés dans `test_a03_locked_fields`.

## Résultats des contrôles (29/11/2026)

| Contrôle | Résultat |
|----------|----------|
| pytest (projet entier) | 137 réussis ; 8 tests web ignorés sans serveurs |
| Tests web Playwright | Contacts : 3 réussis ; Correspondances : 5 réussis (non-régression) |
| Couverture `services/` | 97 % (objectif 90 %) |
| Couverture du module | 92 % (objectif 80 %) |
| ruff, mypy (46 fichiers), `makemigrations --check`, `omni check-deps` | aucune erreur |
| `tsc --noEmit`, ESLint, Prettier | aucune erreur |

## Liste de contrôle finale

- [x] Ruff + mypy ; ESLint + Prettier + `tsc` sans erreur.
- [x] Aucune logique métier dans les vues, serializers ou composants.
- [x] Aucune dépendance déclarée hors noyau ; **Contacts n'importe aucun autre module** : la fusion trouve les références par les relations Django (le serializer d'historique a été déplacé dans le noyau pour éviter une dépendance inverse vers 116).
- [x] Objet commun non dupliqué : c'est lui l'objet commun ; 116 le référence.
- [x] Textes traduisibles (gettext `locale/fr`, i18next `fr`/`en`).
- [x] Champs sensibles déclarés (`email`, `phone`, `address`, `notes` des personnes) et masqués par l'API ; le journal ne copie jamais de valeur personnelle, seulement les noms des champs modifiés.
- [x] Événements documentés et testés (après commit).
- [x] Migrations réversibles (`test_migrations_are_reversible`).
- [x] Pas de secrets, pas de `print`, journalisation `omni.contacts`.
- [x] Matrice de traçabilité complète.

## Défauts trouvés et corrigés pendant le pipeline

| Où | Défaut | Correction |
|----|--------|------------|
| Tests de service | La fusion ne déplaçait aucune référence : vue depuis `Contact`, une clé étrangère d'un autre modèle est `one_to_many`, pas `many_to_one` | Condition corrigée ; tests sur les personnes rattachées, la chaîne de fusions et les courriers |
| Revue de dépendances | La vue Contacts importait un serializer de Correspondances (dépendance inverse) | Serializer d'historique déplacé dans `omni.core.serializers` |
| Cadrage (E6) | Supprimer une fiche liée à un courrier renvoyait une erreur 500 | Plus de suppression : archivage, et 405 sur `DELETE` |
| Intégration 116 | Un courrier pouvait viser une fiche archivée | Refusé à l'enregistrement et à la correction (« Ce contact est archivé ») |

## Points ouverts

1. **Consentements** (add-on conditionnel) : à construire avant l'ouverture à des entités soumises à une loi sur les données personnelles en production.
2. **Segments et pipeline commercial** : hors MVP (décision 1), phase 2.
3. **RLS PostgreSQL** : même point que 116.
4. **Fusion et autres entités** : la fusion reste limitée à une entité ; un « contact partagé » entre entités (spec § 13) n'est pas encore modélisé.
5. **Outils MCP** déclarés (`search_contact`, `get_contact`, `create_contact`), non implémentés.
