# 137 Espaces de travail — Cahier de recette

Couvert par `modules/workplaces/tests/test_workplaces.py` (19 tests).

| N° | Scénario | Résultat attendu |
|---|---|---|
| R01 | Contrat, données par défaut, isolement entre entités | Conformes |
| R02 | Fin avant début ; couleur invalide | Refus RG01 |
| R03 | Créer un espace depuis le modèle Projet | Propriétaire, dossiers, canal, activité ; rétrograder le propriétaire refusé (RG02, RG15) |
| R04 | Transférer la propriété | Nouveau propriétaire, ancien administrateur |
| R05 | Dépasser le quota de membres | Refus RG03 |
| R06 | Un lecteur ajoute un membre ; listes vues par un non-membre | Refus ; listes vides (RG05) |
| R07 | Déposer dans un espace suspendu | Refus RG06 ; possible après réactivation |
| R08 | Invitation acceptée par une autre personne puis par l'invité | Refus puis membre éditeur (RG07) |
| R09 | Demande d'adhésion à un espace privé / ouvert | Refus / approuvée par l'administrateur (RG08) |
| R10 | Fichier trop gros, quota plein | Refus RG04 |
| R11 | Version pendant un verrou ; verrou expiré | Refus ; reprise possible (RG11) |
| R12 | Un lecteur dépose | Refus RG14 |
| R13 | Dossier restreint et droit accordé ; boucle de dossiers | Invisible puis visible ; boucle refusée (RG10) |
| R14 | Lien de partage : interdit, trop long, téléchargé, révoqué | Refus, refus, fichier servi, 404 (RG09) |
| R15 | Corbeille, restauration, purge | Quota libéré (RG16) |
| R16 | Messages, mentions, conversation privée | RG12 respectée |
| R17 | Réponse à un sujet verrouillé | Refus RG13 |
| R18 | Tâche quotidienne | Invitation expirée, espace archivé, deuxième passage sans effet (RG17) |
| R19 | Création par l'API, tableau de bord | 201, code WP-…, 200 |
