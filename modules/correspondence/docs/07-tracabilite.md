# 116 Correspondances — Étape 11 : traçabilité et contrôle qualité

## Matrice de traçabilité

Chaque activité a un service, un point d'API, un écran et au moins un test. Les tests web (Playwright) sont dans `tests/e2e/test_web_flow.py`.

| Activité | Service | Endpoint | Écran | Tests |
|----------|---------|----------|-------|-------|
| A01 Enregistrer un entrant | `register_mail` | `POST /api/v1/correspondence/mails` | `/mail/new` | `test_a01_*` (6), `test_api_register_then_full_cycle`, `test_api_validation_errors_are_field_keyed_422`, web `test_p1_*` |
| A02 Enregistrer un sortant | `register_mail` | `POST /api/v1/correspondence/mails` | `/mail/new` (sens « Sortant ») | `test_a02_*` (2) |
| A03 Imputer | `assign_mail` | `POST …/mails/{id}/assign` | Fiche, panneau Traitement | `test_a03_*`, `test_clerk_registers_but_cannot_assign`, `test_explicit_deny_beats_allow`, web `test_p1_*` |
| A04 Réimputer | `assign_mail` | `POST …/mails/{id}/assign` | Fiche, bouton « Réimputer » | `test_a04_*` (2) |
| A05 Échéance | `set_due_date` | `POST …/mails/{id}/due-date` | Fiche, panneau Traitement | `test_a05_set_due_date`, transitions interdites |
| A06 Prendre en charge | `start_mail` | `POST …/mails/{id}/start` | Fiche | `test_a06_start`, `test_unit_scope_*`, web `test_p1_*` |
| A07 Répondre | `answer_mail` | `POST …/mails/{id}/answer` | `/mail/new?reply_to={id}` | `test_a07_*` (3), `test_a07_answer_emits_registered_then_answered`, web `test_p1_*` |
| A08 Clôturer | `close_mail` | `POST …/mails/{id}/close` | Fiche | `test_a08_*` (2), web `test_p1_*` |
| A09 Classer sans suite | `dismiss_mail` | `POST …/mails/{id}/dismiss` | Fiche, « Classer sans suite » | `test_a09_dismiss_requires_a_reason`, web `test_dismiss_*` |
| A10 Corriger | `update_mail` | `PATCH …/mails/{id}` | `/mail/{id}/edit` | `test_a10_*` (5), `test_api_status_cannot_be_patched` |
| A11 Suivre le registre | `selectors.visible_mails`, `filter_mails` | `GET …/mails?view=open\|overdue&…` | `/mail`, accueil | `test_api_list_views_filters_and_pagination`, `test_api_list_has_no_n_plus_1`, `test_isolation_between_entities`, web `test_unit_scope_and_confidentiality` |
| A12 Fiche et historique | `selectors.allowed_actions`, `core.audit.history` | `GET …/mails/{id}`, `GET …/mails/{id}/history` | `/mail/{id}` | `test_allowed_actions_follow_state_and_rights`, `test_every_action_is_journaled`, `test_confidential_subject_masked_without_right`, web `test_mayor_*` |

Transitions interdites de `05-etats.md` : 23 cas dans `test_forbidden_transition` et 4 dans `test_forbidden_on_outgoing`.

## Résultats des contrôles (29/11/2026)

| Contrôle | Résultat |
|----------|----------|
| pytest (projet entier) | 87 réussis ; 5 tests web ignorés sans serveurs (ils passent avec `OMNI_E2E_URL`) |
| Tests web Playwright | 5 réussis, contre des serveurs réels et les données `seed_correspondence_demo` |
| Couverture `services/` | 97 % (objectif 90 %) |
| Couverture du module | 97 % (objectif 80 %) |
| ruff (`E,F,W,I,B,UP,DJ`) | aucune erreur |
| mypy + django-stubs + drf-stubs | aucune erreur (27 fichiers) |
| `makemigrations --check` | aucune migration manquante |
| Migrations réversibles | `test_migrations_are_reversible` (zero → 0001) |
| `tsc --noEmit`, ESLint (`next/core-web-vitals`, `next/typescript`), Prettier | aucune erreur |

## Liste de contrôle finale

- [x] Ruff + mypy sans erreur ; ESLint + Prettier + `tsc --noEmit` sans erreur. *Black non utilisé : ruff couvre le formatage du projet.*
- [x] Aucune logique métier dans les vues, serializers ou composants : vues → services/selectors ; le front affiche `allowed_actions` calculé par Django.
- [x] Aucune dépendance non déclarée ; profondeur 1 (≤ 3).
- [x] Aucun objet commun dupliqué : `Contact` (9), `Unit`/`Entity` (1), `AuditLog` (6), `User` (2) sont référencés.
- [x] Textes traduisibles : gettext côté Django (`locale/fr`), i18next côté Next.js (`fr` par défaut, `en`). Exceptions documentées : noms propres et exemples de saisie (placeholders « CM », « XAF »).
- [x] Champs sensibles déclarés (`subject`, `summary` si confidentiel) et masqués par l'API.
- [x] Événements documentés (manifeste) et testés : après commit, une seule fois, rien après un rollback.
- [x] Migrations réversibles.
- [x] Pas de secrets, pas de `print` ; journalisation structurée (`omni.correspondence`).
- [x] Matrice de traçabilité complète.

## Défauts trouvés et corrigés pendant le pipeline

| Où | Défaut | Correction |
|----|--------|------------|
| Parcours web | Un poste limité à son unité ne voyait pas la réponse qu'il venait d'écrire | La réponse est rattachée à l'unité qui l'a rédigée (A07) + test |
| Parcours web | Après la dernière action, la confirmation disparaissait du panneau | Le message reste affiché |
| Parcours web | Le menu Compte restait ouvert après le choix de la langue | Fermeture à l'envoi |
| Test de connexion | `token, _ = …` masquait `gettext` : un mauvais mot de passe renvoyait une erreur 500 | Variable renommée |
| mypy | Un champ `data` écrasait la propriété `.data` du serializer d'historique | Champ renommé `details` |
| ruff | `__str__` inséré au milieu de `Meta` faisait sortir l'index du journal de `Meta` | Corrigé ; `makemigrations --check` le confirme |
| ESLint | JSX construit dans des `try/catch` (non protégé par eux) | Chargement dans le `try`, rendu après |

## Points ouverts

1. **Row-Level Security PostgreSQL** : le cloisonnement est appliqué par l'API (moteur de droits) ; la RLS au niveau base reste à écrire quand le projet passera sur PostgreSQL (aujourd'hui SQLite en développement).
2. **Celery** : aucun traitement long dans ce module au MVP, donc pas de `tasks.py`. Les relances automatiques (add-on « Délais et relances ») en auront besoin.
3. **Client d'API généré depuis OpenAPI** (exigence du skill) : le front utilise outlet-orm, demandé explicitement ; le schéma OpenAPI est publié (`/api/v1/schema`, `/api/v1/docs`) pour les autres clients.
4. **Clé UUID** : `Mail` utilise `OmniModel` (UUID) ; `Contact`, `Unit`, `Entity` gardent des entiers jusqu'à leur propre passage au skill.
5. **Outils MCP** déclarés dans le manifeste, non implémentés (phase 4 de la feuille de route).
