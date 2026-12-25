# 48 Gestion locative — Spécification fonctionnelle (v0.2)

## 1. Arbre des fonctionnalités

| Code | Fonctionnalité | Priorité |
|---|---|---|
| F01 | Patrimoine : immeubles, lots, équipements, compteurs | Doit |
| F02 | Mandats de gestion et rattachement des biens | Doit |
| F03 | Baux : création, garanties, activation, préavis, fin | Doit |
| F04 | Appels de loyer prorata, factures (17), annulation motivée | Doit |
| F05 | États des lieux par élément, copie de l'entrée, comparaison | Doit |
| F06 | Encaissements et lettrage automatique, avoirs | Doit |
| F07 | Relances graduées et frais | Doit |
| F08 | Révision annuelle par indice ou taux, plafond | Doit |
| F09 | Régularisation annuelle des charges | Doit |
| F10 | Dépôt de garantie : appel, retenues motivées, restitution | Doit |
| F11 | Incidents et travaux, garantie des équipements, refacturation | Doit |
| F12 | Relevés de gérance et reversement | Doit |
| F13 | Rapports et tableau de bord | Doit |
| F14 | Portail locataire et propriétaire | Add-on |

## 2. Fiches principales

### F06 — Encaisser un paiement du locataire

**Acteurs** : gestionnaire, comptable (`collect_rentcall`). **Déclencheur** : argent reçu.

1. Sur le bail, action « Encaisser » : montant, date, mode, référence.
2. Le paiement reçoit un numéro (P15) et est affecté aux appels ouverts du bail : dépôt d'abord, puis par échéance (RG05).
3. Chaque appel soldé reçoit sa quittance (P02, sans trou) ; la facture du module 17 est encaissée.
4. Le reste éventuel est un avoir, utilisé automatiquement à l'appel suivant.

Critères : étant donné deux appels de 110 000, quand 250 000 sont encaissés, alors les deux sont payés avec quittance et 30 000 restent en avoir ; à l'appel suivant, l'avoir passe sur cet appel.

### F07 — Relancer les impayés

La tâche quotidienne cherche les appels échus non soldés. Pour chacun, elle prend le niveau le plus élevé atteint par le retard (`ReminderLevel.days_late`) et l'envoie une seule fois (RG10). Si le niveau a des frais, un appel de frais est créé.

Critères : appel échu le 5 avril, R1 à 5 jours, R2 à 15 jours : le 12 avril R1 est envoyé, le 13 rien, le 21 R2 avec ses frais.

### F08 — Réviser le loyer

À la date anniversaire (RG06), le loyer devient loyer × indice nouveau / indice de base si le bail suit un indice, sinon loyer × (1 + taux). Une hausse au-delà de P09 est plafonnée. Chaque révision est historisée (`RentRevision`).

### F09 — Régulariser les charges

Pour un bail en provisions (RG11) : charges réelles = dépenses récupérables du lot + part des dépenses récupérables de l'immeuble (surface ou parts égales, P13), au prorata des jours loués dans l'année ; moins les provisions appelées. Solde positif → appel « régularisation » ; solde négatif → avoir. Une année n'est régularisée qu'une fois.

### F10 — Rendre le dépôt

À la fin du bail (RG08) : remboursement = dépôt reçu − retenues motivées (liste ou saisie avec motif si P12) − impayés compensés. La restitution est datée ; au-delà de P11 jours, une alerte est émise chaque jour.

### F12 — Relevé de gérance

Pour un mandat et un mois (RG13) : encaissé sur les biens du mandat (loyers et régularisations, hors dépôts et avoirs) − honoraires (taux × part loyer, ou loyer + charges) − dépenses à la charge du propriétaire (incidents terminés, charges non récupérables) = net à reverser. Le relevé validé est numéroté sans trou (P16), puis payé avec référence. Un relevé validé ne se recalcule plus.

## 3. Règles de gestion

| Code | Règle | Paramètre |
|---|---|---|
| RG01 | Un seul bail en cours par lot ; on loue un lot, pas un immeuble | — |
| RG02 | Loyer positif | — |
| RG03 | Prorata des premières et dernières périodes | — |
| RG04 | Un appel de loyer par période (idempotent) ; annulation d'un appel non payé avec motif | — |
| RG05 | Lettrage du plus ancien, dépôt d'abord ; quittance au paiement intégral | P02, P15 |
| RG06 | Révision une fois par an, par indice ou taux, plafonnée | P09 |
| RG07 | Préavis → date de fin ; fin après l'état des lieux de sortie | — |
| RG08 | Dépôt ≤ P04 mois ; retenues motivées ; restitution datée | P04, P11, P12 |
| RG09 | État des lieux d'entrée signé avant activation ; comparaison élément par élément | P05 |
| RG10 | Relance au plus haut niveau atteint, une fois par niveau, frais | — |
| RG11 | Régularisation des charges récupérables au prorata | P13 |
| RG12 | Mandat : taux, jour de reversement, propriétaire repris sur le bien | P14 |
| RG13 | Relevé : encaissé − honoraires − dépenses ; numéro sans trou ; négatif reporté | P16 |
| RG14 | Garantie exigée pour un bail d'habitation si P08 | P08 |
| RG15 | Équipement sous garantie : pas de refacturation ; réparation au locataire → appel de frais | — |

## 4. Notifications

| Code | Événement | Destinataires |
|---|---|---|
| N01 | `property_rental.reminder.sent` | Locataire (courrier ou SMS via 10), gestionnaire |
| N02 | `property_rental.deposit.refund_overdue` | Gestionnaire, administrateur |
| N03 | `property_rental.lease.ending` | Gestionnaire (60 jours avant) |
| N04 | `property_rental.statement.validated` | Propriétaire |

## 5. Rapports

| Code | Rapport | Service |
|---|---|---|
| R01 | Impayés avec niveau de relance | `arrears` |
| R02 | Taux d'occupation | `occupancy` |
| R03 | État locatif | `rent_roll` |
| R04 | Relevé de gérance | `build_statement` |
| R05 | Dépôts détenus et à restituer | `deposits_held` |

## 6. Droits par défaut

| Action | Gestionnaire | Comptable | Technicien | Administrateur |
|---|---|---|---|---|
| Biens, baux, états des lieux | ✓ | lecture | lecture | ✓ |
| Appels, encaissements, relances | ✓ | ✓ | — | ✓ |
| Incidents | ✓ | lecture | ✓ | ✓ |
| Relevés : construire, valider | ✓ | ✓ | — | ✓ |
| Relevés : payer | — | ✓ | — | ✓ |
| Paramètres | — | — | — | ✓ |
