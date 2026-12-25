# 10 Calendrier — Étape 11 : traçabilité et contrôle qualité

Statut : **terminé** (29/11/2026).

## Matrice de traçabilité

| Fonctionnalité | Règles | Paramètres | Activités | Service | Endpoint | Écran | Tests |
|----------------|--------|------------|-----------|---------|----------|-------|-------|
| F01 Calendriers | RG01–RG03 | — | A14, A15 | `ensure_personal_calendar`, `create_calendar`, `update_calendar`, `set_calendar_active` | `GET/POST calendars`, `PATCH calendars/{id}`, `POST …/deactivate`, `…/reactivate` | Gérer les calendriers | `test_f01_*`, `test_calendars_endpoints`, e2e `test_f11_*` |
| F02 Créer | RG04–RG07, RG11, RG14 | P01, P02, P04, P05, P07, P10, P11 | A01–A04 | `create_event` | `POST events` | Nouvel événement | `test_f02_*`, `test_create_reads_wall_time…`, `test_validation_errors_are_422`, e2e `test_f02_…` |
| F03 Chevauchements | RG07 | P08 | A02, A08 | `selectors.conflicts`, `_check_conflicts` | `POST events/conflicts` | Formulaire (vérifier les disponibilités) | `test_f03_*`, `test_conflicts_endpoint`, e2e |
| F04 Inviter, répondre | RG09, RG10, RG14 | P09 | A03, A05–A07 | `create_event`, `answer_invitation` | `POST events/{id}/answer` | Fiche (réponse) | `test_f04_*`, `test_transitions_through_api`, e2e |
| F05 Modifier | RG05–RG10 | P08, P10 | A08, A10 | `update_event`, `confirm_event` | `PATCH events/{id}`, `POST …/confirm` | Modifier l'événement | `test_f05_*`, `test_confirm_tentative` |
| F06 Annuler | RG08 | — | A09 | `cancel_event` | `POST events/{id}/cancel` | Fiche (annuler) | `test_f06_*`, `test_transitions_through_api`, e2e |
| F07 Consulter | RG12, RG13 | P03–P06 | A11, A12 | `visible_calendars`, `visible_events`, `filter_events` | `GET events`, `GET calendars/context` | Agenda (jour, semaine, mois, liste) | `test_f07_*`, `test_list_range…`, `test_list_has_no_n_plus_one`, e2e `test_f07_f09_*` |
| F08 Rappels | RG12 | P02 | A13 | `set_my_reminders`, `acknowledge_reminder`, `due_reminders` | `POST events/{id}/reminders`, `POST reminders/{id}/acknowledge` | Bandeau des rappels, fiche | `test_f08_*`, `test_context_endpoint` |
| F09 Confidentialité | RG13 | P07 | A05, A11 | `can_see_detail` (sérialiseurs, conflits, ics) | toutes les lectures | Bloc « Occupé » | `test_f09_*`, `test_list_range_and_private_masking`, e2e |
| F10 Historique | — | — | A08–A10 | `audit.log` dans chaque service | `GET events/{id}/history` | Fiche (historique) | `test_transitions_through_api`, `test_f05_rg09_*` |
| F11 Export iCalendar | RG11, RG13 | P11, P12 | — | `ics.render` | `GET events/{id}/ics`, `GET events/export` | Fiche, agenda | `test_ics_export_and_p12`, e2e `test_f11_*` |
| RG15 Externes | RG15 | P13 | — | `anonymise_external_participants` | commande `calendar_anonymise` | — | `test_rg15_*` |
| R01, R02 | — | — | — | `report_activity`, `report_answers` | `GET reports` | Rapports | `test_reports_r01_r02`, `test_reports_need_right` |
| Configuration | — | P01–P13 | — | `settings.py` (C01–C04) | `/config/calendar/settings|status` | Configuration → Agenda | `test_configuration_checks`, `test_settings_screen_lists_13_parameters`, e2e |
| Catégories | 3.2 | — | — | `install_default_categories`, migration 0002, signal | `GET calendars/context` | Formulaire (catégorie) | `test_new_entity_gets_default_categories`, `test_category_in_use_cannot_be_deleted` |
| Événements du bus | — | — | — | `events.emit` (après commit) | — | — | `test_events_after_commit` |

## Liste de contrôle finale

- [x] Grille S01–S31 décidée pour Événement et Calendrier.
- [x] Fiches complètes F01–F11, avec critères d'acceptation devenus tests.
- [x] Aucune valeur variable en dur : 13 paramètres, une liste de valeurs ; les états restent des énumérations fermées.
- [x] Contrôles C01–C04 implémentés et exposés.
- [x] ruff, mypy, tsc, eslint, prettier sans erreur.
- [x] Pas de logique métier dans les vues, sérialiseurs ou composants : `allowed_actions` vient du sélecteur, le masquage RG13 est appliqué par l'API.
- [x] Dépendances : aucune hors noyau ; aucun objet commun dupliqué (Entity, Unit, User).
- [x] Textes traduisibles : 68 messages Django, clés i18next fr / en à parité.
- [x] Champs sensibles déclarés (titre, description, lieu, participants), masqués pour les événements privés.
- [x] Événements documentés et testés (après commit, destinataires listés).
- [x] Migrations réversibles (0001, 0002 testées en aller-retour).
- [x] Pas de secrets ni de `print` ; journalisation `omni.calendar`.
- [x] Couverture : services 99 %, sélecteurs 92 %, API 98 %, module 93 %.

## Points ouverts

1. **Notifications** : N01–N05 livrées par le module 5 (29/11/2026) ; N06 (rappel par courriel ou SMS) attend un planificateur.
2. **Récurrence, synchronisation, salles, visio** : add-ons prévus (§ 3.8), non développés.
3. **Assistant de configuration** (§ 3.7) : l'écran Configuration et les contrôles couvrent les étapes 1, 2 et 6 ; l'assistant guidé reste à faire pour tous les modules.
4. **Catégories dans l'export YAML** : attend l'extension du transport aux listes de valeurs.
