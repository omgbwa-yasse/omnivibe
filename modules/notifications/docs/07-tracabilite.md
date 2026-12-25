# 5 Notifications — traçabilité et contrôle qualité

| Activité | Service | Endpoint | Écran | Tests |
|----------|---------|----------|-------|-------|
| A01 Créer | `services.deliver`, `rules.RULES`, `handlers.register` | (bus) | — | `test_a01_*` (3), `test_every_rule_listens_to_a_declared_event`, `test_system_task_*`, `test_end_to_end_with_the_tasks_module` |
| A02 Courriel | `send_email` | — | — | `test_a02_*` (2) |
| A03 Lire | `mark_read` | `POST /notifications/{id}/read` | `/notifications` (clic) | `test_a03_a04_read_and_isolation` |
| A04 Tout lire | `mark_all_read` | `POST /notifications/read-all` | `/notifications` | idem |
| A05 Purger | `purge` | commande `notifications_purge` | — | `test_a05_*`, `test_purge_command` |
| A06 Consulter | `NotificationViewSet` | `GET /notifications`, `…/unread-count` | `/notifications`, cloche de la barre | `test_a03_a04_*`, `test_api_requires_authentication` |
| P02 | `settings.muted` | `/config/notifications/settings` | Configuration → Notifications | `test_p02_muted_rule_is_skipped` |
| C01 | `settings.email_server` | `/config/notifications/status` | Configuration → Notifications | `test_c01_email_server_check` |
| RG04 | `handlers._handler` | — | — | `test_handler_failure_never_breaks_the_publisher` |

## Contrôles (29/11/2026)

| Contrôle | Résultat |
|----------|----------|
| pytest (projet) | 366 réussis, 22 ignorés (parcours web sans serveurs) |
| Module | 15 tests, couverture 97 % |
| ruff, mypy, `makemigrations --check`, `check-deps` | aucune erreur |
| tsc, ESLint, Prettier | aucune erreur |
| Essai réel | imputation d'un courrier au Service technique → une notification pour son chef, aucun doublon par la tâche de l'add-on, cloche « 1 non lue » |

## Points ouverts

1. **Rappels de l'Agenda par courriel (N06)** : les rappels restent affichés dans le bandeau de l'Agenda ; leur envoi demande un planificateur (Celery) qui lise les rappels dus.
2. **SMS, WhatsApp, push** : add-ons prévus.
3. **Modèles de texte personnalisables** : attendent 121 Moteur de documents.
4. **Mise à jour en direct** : le compteur se rafraîchit à chaque page, sans WebSocket.
5. **Parcours web Playwright** pour la page Notifications : à ajouter.
