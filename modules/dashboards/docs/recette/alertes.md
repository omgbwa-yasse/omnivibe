# Recette — Alertes et historique

| # | Action | Résultat attendu | OK/KO |
|---|--------|------------------|-------|
| A01 | Marc crée l'alerte « Tickets hors délai ≥ 3 » | Statut « Surveillée » | |
| A02 | 3 tickets passent hors délai ; `dashboards_daily` | Statut « Déclenchée », Marc notifié | |
| A03 | Relancer `dashboards_daily` sans changement | Pas de deuxième notification | |
| A04 | Les tickets sont résolus, `dashboards_daily`, puis de nouveau 3 hors délai | Nouvelle notification | |
| A05 | Eva tente de créer une alerte | Refus (droit `dashboards.alerts`) | |
| H01 | `dashboards_daily` deux fois le même jour | Un seul instantané par indicateur | |
| H02 | Widget « Tickets ouverts » en tendance sur 7 jours, avec un instantané d'il y a 8 jours | Flèche et écart corrects | |
| H03 | P03 = 30, instantané de 40 jours | Purgé par `dashboards_daily` | |
