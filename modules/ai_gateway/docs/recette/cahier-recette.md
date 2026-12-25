# 140 — Cahier de recette

| # | Scénario | Attendu | Preuve |
|---|---|---|---|
| 1 | Catalogue | Tâches, Archivage, Agenda, Boulangerie présents ; 8, 139 et 140 absents | test_catalog_reaches_modules_without_ai_code |
| 2 | `help` | Seuls les modules où la personne a des droits | test_help_follows_the_rights |
| 3 | Créer puis terminer une tâche | Aperçu sans ligne, confirmation, `ref: @tasks/tasks/…`, auteur = la personne | test_write_preview_confirm_on_a_drf_module |
| 4 | Droits et entité | Sans droit : refus ; autre entité : rien | test_rights_and_isolation_are_the_modules |
| 5 | Politique lecture, champ inconnu | Écriture refusée | test_policy_and_protected_fields |
| 6 | Action à effet externe | Aperçu « not simulated », vue non appelée | test_actions_with_outside_effects_are_not_simulated |
| 7 | `call` | Route existante ; route du 139 refusée | test_call_any_route |
| 8 | UUID | Acceptés | test_ids_may_be_uuids |
| 9 | Commandes groupées | Une sortie par ligne ; lecture et écriture séparées | test_batch_of_commands_in_one_call |
| 10 | Historique et règles | Anciens résultats coupés, règles ajoutées, réglables | test_history_is_shaped_and_rules_added |
| 11 | Couverture | Droit requis | test_coverage_endpoint |
| 12 | Navigateur (23/12/2026) | Écran divisé ; liste d'archives avec liens ; panneau ouvert après navigation ; classement confirmé (historique au nom de l'utilisateur) ; réunion créée avec lien vers l'Agenda ; aucune erreur console | Vérifié avec un faux modèle local |
