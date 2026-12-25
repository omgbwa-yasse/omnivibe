# Recette — Tableaux de bord

Données de départ : modules 35 et 134 activés avec des données ; Diane directrice (tous droits dashboards,
helpdesk.report, maintenance.report sur l'entité) ; Marc chef informatique (use, share, alerts, helpdesk.report) ;
Eva technicienne (use) ; Hugo assistant RH (use).

| # | Action | Résultat attendu | OK/KO |
|---|--------|------------------|-------|
| T01 | `dashboards_defaults` puis Eva ouvre Tableaux de bord | Tableau « Direction » ; widgets Helpdesk « Accès restreint » | |
| T02 | Diane ouvre le même tableau | Chiffres affichés | |
| T03 | Marc crée « Support », ajoute « Tickets ouverts » en barres | Barres par priorité | |
| T04 | Marc ajoute « Tickets résolus à temps », objectif 90, alerte 70 | Couleur selon la valeur | |
| T05 | Eva tente d'ajouter un indicateur Helpdesk à son tableau | Absent du catalogue | |
| T06 | Marc partage « Support » à l'unité Informatique | Eva le voit, Hugo non | |
| T07 | Eva renomme « Support » | Bouton absent ; refus par l'API (403) | |
| T08 | Eva copie « Support » | Copie privée modifiable | |
| T09 | Diane rend « Direction » par défaut, Eva choisit « Ouvrir par défaut » sur sa copie | Eva arrive sur sa copie | |
| T10 | Diane archive « Support » | Disparaît des listes ; restaurable | |
| T11 | Ajouter un 25ᵉ widget (P01 = 24) | Refus | |
