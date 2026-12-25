# Recette — Réponses, rapport définitif et suivi

**Données de départ** : la mission du cahier « missions » au scénario M09 (rapport provisoire, constat F1 majeur).

| N° | Scénario | Actions | Résultat attendu | OK/KO |
|----|----------|---------|------------------|-------|
| S01 | Réponse manquante | Awa émet le rapport définitif | Refus « Pas encore de réponse pour : F1 » | |
| S02 | Risque accepté non motivé | Marc répond « Risque accepté » sans texte | Refus « Expliquez pourquoi » | |
| S03 | Accord sans action | Marc répond « D'accord » ; Awa émet | Refus « Constats acceptés sans action : F1 » | |
| S04 | Action | Marc ajoute « Circuit de signature », porteuse Inès, échéance dans 30 jours | Action ouverte, inscrite au journal | |
| S05 | Rapport définitif | Awa émet | Statut « Rapport émis » ; dernier audit du domaine = aujourd'hui ; Marc et Inès notifiés | |
| S06 | Non-conformité | Paul clique « Ouvrir une non-conformité Qualité » sur F1, puis recommence | NC créée (source « audit ») et numéro affiché ; 2e fois refusée | |
| S07 | Rappels | Échéance à J+3 ; lancer `internal_audit_daily` deux fois le même jour | 1 rappel à Inès, rien la 2e fois | |
| S08 | Retard | Lendemain de l'échéance, lancer la commande | Alerte « action en retard » à Inès et Paul | |
| S09 | Réalisation | Inès déclare l'action réalisée avec une preuve | Statut « Réalisée » ; Paul notifié | |
| S10 | Clôture bloquée | Awa clôt | Refus « 1 action(s) ne sont pas encore soldées » | |
| S11 | Rejet | Paul rouvre l'action sans motif, puis avec un motif | Refus, puis action « Ouverte » avec le motif | |
| S12 | Vérification | Inès la réalise de nouveau ; Paul valide ; Awa clôt | Action « Vérifiée » ; mission « Close » | |
| S13 | Réponses en retard | Rapport provisoire non répondu après le délai P05 ; lancer la commande | Alerte « réponses en retard » à Marc et Paul | |
| S14 | Indicateurs | Ouvrir un tableau de bord avec les indicateurs `internal_audit.*` | Valeurs cohérentes avec R01–R03 | |
