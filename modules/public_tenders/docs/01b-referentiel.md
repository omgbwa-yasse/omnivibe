# Référentiel métier — Marchés publics

## Texte de référence des valeurs livrées
[Décret n° 2018/366 du 20 juin 2018 portant Code des marchés publics du Cameroun](https://minfi.gov.cm/wp-content/uploads/2023/06/INTEGRAL_Code_des_marches_publics_ULTIMATE.pdf). Ces valeurs sont **à vérifier** par l'entreprise : le contrôle C03 le rappelle tant que « vérifié » n'est pas coché.

| Article | Élément | Dans le module |
|---|---|---|
| 89 | 25 à 50 jours ouvrables pour soumettre (20 à 90 selon les cas) | Date limite saisie depuis l'avis |
| 90 | Pièces administratives ; caution valable 30 jours au-delà des offres | Types de pièces, RG07 |
| 92 | Absence de caution : rejet de l'offre | RG07 bloque le dépôt |
| 138, 139, 141 | Caution définitive de 2 à 5 %, retenue de 10 % au plus, caution fournie en 20 jours | RG10, RG14 |
| 160 | Avance de 20 % (40 % en fournitures), remboursée entre 40 et 80 % d'exécution | RG14, RG16 |
| 168, 169 | Pénalités de 1/2000 puis 1/1000 par jour, 10 % au plus | RG16 |
| 170 à 175 | Recours : 14 jours ouvrables avant l'ouverture, 3 après l'ouverture ou l'analyse, 5 après le résultat | RG12 |

La validité de 3 mois des attestations vient des dossiers d'appel d'offres courants, pas du code.

## Glossaire
| Terme | Classe |
|---|---|
| Avis d'appel d'offres | `Notice` |
| Réponse, offre | `Bid` |
| Pièce du dossier | `Piece` |
| Coffre | `VaultDocument` |
| Bordereau des prix | `PriceLine` |
| Caution, garantie | `Guarantee` |
| Groupement | `Partner` |
| Décompte | `Statement` |
| Ordre de service, avenant, réception | `ServiceOrder`, `Amendment`, `Acceptance` |

## Sous-domaines
| SD | Objets | Entrée → vie → sortie |
|---|---|---|
| SD01 Référentiels | Règles, jours fériés, types de pièces, critères, motifs | Livrés, modifiés, désactivés |
| SD02 Veille | Avis, lots, acheteurs, alertes | Saisie ou import → suivi → réponse ou mise à l'écart |
| SD03 Décision | Réponse, grille | Étude → demande → go ou no go |
| SD04 Dossier | Pièces, coffre, références, personnel | Liste → préparation → contrôle → dossier .zip |
| SD05 Prix et garanties | Bordereau, groupement, cautions | Saisie ou import → marge → caution délivrée puis libérée |
| SD06 Dépôt et résultat | Ouverture des plis, recours | Dépôt → ouverture → gagné ou perdu → recours |
| SD07 Exécution | Marché, ordres, avenants, décomptes, réceptions | Attribution → exécution → réceptions |

## Profondeur
| Dimension | Couverture |
|---|---|
| Référentiels, types | SD01, tous modifiables par entité |
| Physique, prêts | Exclu : le dépôt papier est tracé par le récépissé |
| Numérique, versions | Pièces jointes ; versions et travail à plusieurs par l'add-on Bureau |
| Opérations de masse | Imports, actions groupées des listes |
| Conformité | Règles par pays, deux personnes pour décider et pour contrôler, journal |
| Interopérabilité | Import .xlsx et .csv, export des listes, dossier .zip, API |
| Publication | Exclue : aucune donnée n'est publique |
| IA | Deux outils de lecture dans l'assistant, aucun code IA dans le module |
| Pilotage | Dix indicateurs |
