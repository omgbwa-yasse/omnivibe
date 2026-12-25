# Recette — Non-conformités et actions

Données de départ : `quality_defaults` lancé ; Rachel responsable qualité (tous droits), Victor vérificateur
(declare, view, verify, report), Paul pilote du processus S01 Achats (declare), Ana et Bruno opérateurs (declare).

| # | Action | Résultat attendu | OK/KO |
|---|--------|------------------|-------|
| N01 | Ana déclare « Capsules défectueuses », processus S01, catégorie Produit | NC-AAAA-0001, gravité Majeure, responsable Paul, Paul notifié | |
| N02 | Ana déclare une réclamation sans nom de client | Refus | |
| N03 | Bruno consulte la liste | N01 invisible (il n'y est pour rien) | |
| N04 | Paul démarre l'analyse et ajoute une action sans cause racine | Refus (RG02) | |
| N05 | Paul saisit la cause racine, ajoute une action pour Bruno | NC « En traitement », Bruno notifié, échéance J+30 | |
| N06 | Bruno réalise l'action sans compte rendu, puis avec | Refus, puis NC « À vérifier », Rachel et Victor notifiés | |
| N07 | Bruno tente de vérifier sa propre action (s'il avait le droit) | Refus (RG04) | |
| N08 | Victor juge l'action non efficace | NC de nouveau « En traitement » | |
| N09 | Paul ajoute une 2ᵉ action, Bruno la réalise, Victor la juge efficace | NC « Close », Ana notifiée | |
| N10 | Rachel tente de modifier la NC close | Refus | |
| N11 | NC mineure avec correction : Rachel « Clore par la correction » | Close sans action | |
| N12 | Rachel annule une NC sans motif, puis avec | Refus, puis « Annulée » et ses actions ouvertes annulées | |
| N13 | Action en retard, `quality_daily` deux jours de suite | Une seule relance (P07 = 7) | |
