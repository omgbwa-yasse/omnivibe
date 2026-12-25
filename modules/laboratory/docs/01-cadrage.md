# 01 — Cadrage : 40 Laboratoire (`laboratory`)

**Objet** : catalogue des analyses avec valeurs de référence, demandes, prélèvements, saisie des résultats avec interprétation automatique, validation biologique, remise du compte rendu et facturation.
**Utilisateurs** : accueil (demandes), technicien (prélèvement, saisie), biologiste (validation, conclusion), administrateur.
**Dépendances** : 9 Contacts (patient), 17 Ventes (factures). Liens avec 39 Hôpital et l'imagerie (DICOM) : add-ons ultérieurs.
**Normes** : bonnes pratiques de biologie médicale (ISO 15189) pour la traçabilité (prélevé le, saisi par, validé par) et la séparation saisie / validation ; codification LOINC prévue en add-on.

## Règles
| Code | Règle |
|------|-------|
| RG01 | Seules les analyses actives du catalogue sont demandables |
| RG02 | Un prélèvement exige au moins une analyse |
| RG03 | Passage à « résultats saisis » seulement quand chaque analyse a un résultat |
| RG04 | Interprétation : bas, normal, élevé selon les valeurs de référence, critique au-delà des seuils, anormal si le texte diffère du résultat attendu |
| RG05 | Validation par une autre personne que celle qui a saisi les résultats (P03) |
| RG06 | Résultats figés après validation (réouverture motivée possible) |
| RG07 | La remise du compte rendu facture les analyses au patient |
| RG08 | Résultats attendus : prélèvement + délai le plus long ; urgent plafonné à P05 heures, majoré de P04 % |
| RG09 | Compte rendu disponible seulement après validation |

## Paramètres
P01 numérotation (LAB-AAAA-000001), P02 taxe (0 %), P03 séparation saisie/validation (oui), P04 majoration urgente (0 %), P05 délai urgent (2 h).

## Écrans
Génériques `/apps/laboratory` : tableau de bord (à prélever, en cours, à valider, en retard, valeurs critiques, remis du jour), demandes (action « compte rendu »), résultats, catalogue (10 analyses courantes livrées).

## Hors périmètre de cette version
Étiquettes et codes-barres des tubes, automates (HL7/ASTM), imagerie, valeurs de référence par âge et sexe, LOINC, envoi du compte rendu au prescripteur.
