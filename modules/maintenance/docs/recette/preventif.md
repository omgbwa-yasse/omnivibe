# Cahier de recette — Préventif et réglementaire (SD03, SD07)

| # | Données de départ | Action | Résultat attendu | OK/KO |
|---|-------------------|--------|------------------|-------|
| 1 | Plan tous les 30 jours, dernière réalisation il y a 25 jours | Lancer la génération | Un ordre préventif, échéance dans 5 jours | |
| 2 | Même plan, ordre ouvert | Relancer la génération | Aucun nouvel ordre (RG16) | |
| 3 | Plan compteur 500 h, compteur à 499 h | Saisir 510 h | Un ordre préventif créé | |
| 4 | Ordre préventif du n° 3 | Terminer | Plan : dernière valeur 510, prochaine 1 010 | |
| 5 | Compteur à 510 h | Saisir 400 h | Refus (relevé inférieur) | |
| 6 | Plan réglementaire | Terminer sans résultat ni certificat | Refus | |
| 7 | Équipement avec plans actifs | Réformer | Plans désactivés | |
