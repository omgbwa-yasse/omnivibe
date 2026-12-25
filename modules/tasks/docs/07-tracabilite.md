# 12 Tâches — Étape 11 : traçabilité et contrôle qualité

## Matrice de traçabilité

Tests web : `tests/e2e/test_web_flow.py`. Add-on : `addons/correspondence_tasks/tests/test_handlers.py`.

| Activité | Service | Endpoint | Écran | Tests |
|----------|---------|----------|-------|-------|
| A01 Créer | `create_task` | `POST /api/v1/tasks` | `/tasks/new` | `test_a01_*` (5), `test_api_cycle`, web `test_a01_a02_a05_a06_*` |
| A02 Sous-tâche | `create_task(parent=…)` | `POST /api/v1/tasks` (`parent_id`) | `/tasks/new?parent=…` | `test_a02_subtask_one_level_only`, `test_api_cycle`, web |
| A03 Affecter | `assign_task` | `POST …/{id}/assign` | Fiche, panneau Actions | `test_a03_assign`, `test_api_cycle`, add-on `test_reassignment_moves_the_task` |
| A04 Modifier | `update_task` | `PATCH …/{id}` | `/tasks/{id}/edit` | `test_a04_*` (5), `test_api_status_cannot_be_patched_and_no_delete` |
| A05 Prendre en charge | `start_task` | `POST …/{id}/start` | Fiche, tableau | `test_a05_*`, web (fiche et tableau) |
| A06 Terminer | `complete_task` | `POST …/{id}/complete` | Fiche, tableau | `test_a06_*` (2), add-on `test_answer_completes_the_task`, web |
| A07 Annuler | `cancel_task` | `POST …/{id}/cancel` | Fiche | `test_a07_*`, `test_author_without_rights_can_cancel_own_task`, web `test_a07_*` |
| A08 Rouvrir | `reopen_task` | `POST …/{id}/reopen` | Fiche | `test_a08_*` (2) |
| A09 Lister, tableau | `selectors.visible_tasks`, `filter_tasks` | `GET /api/v1/tasks?scope=&state=&q=` | `/tasks`, `/tasks?view=board` | `test_api_scopes_and_filters`, `test_visibility_scope_and_own_tasks`, `test_api_list_has_no_n_plus_1`, web |
| A10 Consulter | `selectors.allowed_actions`, `core.audit.history` | `GET …/{id}`, `GET …/{id}/history` | `/tasks/{id}` | `test_assignee_can_progress_*`, web `test_a07_*` (maire) |
| Add-on : imputation → tâche | `handlers.on_mail_assigned` | événement `mail.assigned` | Tableau « Mon unité », lien sur la fiche courrier | `test_assignment_creates_one_task_for_the_unit`, web `test_addon_mail_assignment_creates_a_unit_task` |
| Add-on : fin du courrier → tâche terminée | `handlers.on_mail_finished` | `mail.answered/closed/dismissed` | — | `test_answer_*`, `test_dismiss_*`, `test_handler_failure_does_not_break_the_mail` |

Transitions interdites : 13 cas dans `test_forbidden_transition`.

## Résultats des contrôles (29/11/2026)

| Contrôle | Résultat |
|----------|----------|
| pytest (projet entier) | 186 réussis ; 11 tests web ignorés sans serveurs |
| Tests web | Tâches 3, Contacts 3, Correspondances 5 : réussis (le test de fusion de Contacts s'ignore si le doublon de démonstration a déjà été fusionné) |
| Couverture `services/` | 99 % (objectif 90 %) ; add-on 92 % ; module 98 % |
| ruff, mypy (67 fichiers), `makemigrations --check`, `omni check-deps` | aucune erreur |
| `tsc`, ESLint, Prettier | aucune erreur |

## Liste de contrôle finale

- [x] Lint, types et format sans erreur (Python et front).
- [x] Pas de logique métier dans vues, serializers ou composants : boutons et tableau affichent `allowed_actions`, calculé par les mêmes règles que les services (`_require` réutilise `selectors.allowed_actions`, ils ne peuvent pas diverger).
- [x] Aucune dépendance hors noyau ; le lien vers un objet d'un autre module est textuel (`source_type`, `source_id`).
- [x] Add-on : ne modifie pas le module parent, s'abonne à ses événements, sans table propre ; une panne de l'add-on n'affecte jamais le courrier (test dédié).
- [x] Textes traduisibles (gettext, i18next) ; titre de la tâche automatique traduit (« Traiter le courrier … »).
- [x] Événements après commit, testés. Migrations réversibles.
- [x] Pas de suppression (405) ; journal de chaque action ; création automatique marquée `system`.

## Défauts trouvés et corrigés pendant le pipeline

| Où | Défaut | Correction |
|----|--------|------------|
| Test N+1 | La liste faisait une requête par tâche pour le nom de l'auteur | `select_related("created_by")` |
| Revue skill | Le tableau affichait des boutons que l'utilisateur ne pouvait pas utiliser | `allowed_actions` sur chaque ligne, avec cache des droits par requête ; test : même nombre de requêtes pour 5 ou 15 tâches |
| Conception add-on | Une erreur de l'add-on, exécuté après le commit du courrier, aurait renvoyé une erreur 500 pour un courrier pourtant enregistré | Gestionnaires protégés et journalisés |
| mypy | Accès à `task.parent` sans garde | Corrigé |

## Points ouverts

1. **Activation de l'add-on par client** : l'add-on est actif dès qu'il est chargé ; le registre (module 3) ne gère pas encore l'activation par tenant.
2. **Synchronisation partielle** : prendre en charge le courrier ne démarre pas la tâche (et inversement) ; à décider.
3. **Glisser-déposer, récurrence, suivi du temps** : add-ons facultatifs, non livrés.
4. **Notifications** à l'affectation : attendent le module 5.
5. **Outils MCP** déclarés (`my_tasks`, `create_task`, `complete_task`), non implémentés.
