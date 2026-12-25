# Cahier de recette — Correctif (SD05, SD06)

| # | Données de départ | Action | Résultat attendu | OK/KO |
|---|-------------------|--------|------------------|-------|
| 1 | Un opérateur avec `request` | Signaler une panne « équipement arrêté » sur la pompe | Demande DI-… à l'état Nouvelle, le chef d'équipe est notifié | |
| 2 | Demande n° 1 | Le chef d'équipe accepte | Ordre OT-… correctif, priorité Urgente, « arrête l'équipement » | |
| 3 | Ordre n° 2 | Planifier : technicien, date | État Planifié, le technicien est notifié | |
| 4 | Ordre planifié | Le technicien démarre | État En cours ; équipement En panne | |
| 5 | Ordre en cours | Terminer sans codes de défaillance | Refus : mode, cause, remède obligatoires | |
| 6 | Ordre en cours | Terminer avec rapport et codes | État Terminé ; équipement En service ; temps d'arrêt calculé | |
| 7 | Ordre terminé | Le technicien tente de valider | Bouton absent ; refus par l'API | |
| 8 | Ordre terminé | Le responsable valide | État Validé | |
| 9 | Ordre validé | Tenter d'annuler | Refus (409) | |
