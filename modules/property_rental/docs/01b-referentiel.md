# 48 Gestion locative — Référentiel métier (v0.2)

## 1. Normes, lois et matrice de conformité

| Référence | Élément | Couverture | Champ, fonction ou exclusion |
|---|---|---|---|
| Bail d'habitation (loi du pays) | Durée, préavis | Oui | `Lease.notice_months`, RG07 |
| Bail d'habitation | Dépôt plafonné | Paramètre | P04 `deposit.max_months`, RG08 |
| Bail d'habitation | Restitution du dépôt dans un délai | Paramètre | P11 `deposit.refund_days`, alerte `deposit.refund_overdue` |
| Bail d'habitation | Retenues justifiées | Oui | `DepositDeduction` (motif, preuve), P12 |
| Bail | Révision annuelle par indice | Oui | `IndexSeries`, `IndexValue`, `RentRevision`, RG06, plafond P09 |
| Bail | Quittance sur paiement intégral | Oui | `RentCall.receipt_number`, séquence sans trou |
| Bail | État des lieux contradictoire | Oui | `Inspection`, `InspectionItem`, signature, RG09 |
| Charges récupérables | Liste des charges et régularisation annuelle | Oui | `ChargeType.recoverable`, `ChargeSettlement`, RG11 |
| Mandat de gestion | Mandat écrit, numéroté, honoraires | Oui | `ManagementMandate`, P14, RG12 |
| Mandat de gestion | Reddition des comptes au mandant | Oui | `OwnerStatement`, RG13 |
| Bail commercial (OHADA AUDCG, art. 101 et s.) | Bail professionnel, révision | Partiel | `Lease.kind = commercial` ; la procédure de renouvellement reste hors périmètre |
| Données personnelles (125) | Locataires, garants | Oui | Contacts du module 9 ; conservation selon 125 |

À vérifier par le client : le plafond du dépôt et le délai de restitution au Cameroun. Le module les livre comme paramètres modifiables.

## 2. Logiciels de référence

| Fonctionnalité | Logiciels de gestion locative du marché | Décision |
|---|---|---|
| Appels et quittances automatiques | Oui | Retenue (RG02–RG05) |
| Lettrage des encaissements | Oui | Retenue : le plus ancien d'abord, avoir conservé |
| Relances graduées et frais | Oui | Retenue, niveaux paramétrables |
| Régularisation des charges au prorata | Oui | Retenue (surface ou parts égales, P13) |
| Comparaison des états des lieux | Oui, avec photos | Retenue (lien de photo par élément) |
| Comptabilité mandant complète | Oui | Écartée : via 13 Comptabilité |
| Portail locataire | Oui | Add-on `rental_portal` |

## 3. Glossaire

| Terme | Définition | Classe |
|---|---|---|
| Bail | Contrat de location d'un lot | `Lease` |
| Appel de loyer | Somme demandée pour une période | `RentCall` |
| Quittance | Preuve du paiement intégral d'un appel | `RentCall.receipt_number` |
| Encaissement | Argent reçu du locataire | `TenantPayment` |
| Lettrage | Affectation d'un encaissement à des appels | `Allocation` |
| Relance | Rappel d'un impayé, par niveau | `Reminder`, `ReminderLevel` |
| Régularisation | Écart entre provisions et charges réelles | `ChargeSettlement` |
| Mandat de gestion | Pouvoir du propriétaire au gestionnaire | `ManagementMandate` |
| Relevé de gérance | Compte rendu mensuel au propriétaire | `OwnerStatement` |
| Retenue sur dépôt | Somme gardée sur le dépôt, motivée | `DepositDeduction` |

## 4. Liste de profondeur

| # | Dimension | Couverture |
|---|---|---|
| D01 | Référentiels | Types de biens, types de charges, niveaux de relance, indices |
| D02 | Types configurables | `PropertyType`, `ChargeType` (récupérable), `ReminderLevel` |
| D03 | Métadonnées | Exclu : champs personnalisés via 81 Studio |
| D04 | Entrée | Création des biens, mandats, baux ; mandat reçu de 61 (origine) |
| D05 | Vie | Révision, préavis, incidents, relances |
| D06 | Physique | Biens hiérarchiques (immeuble → lots), équipements, compteurs, clés |
| D07 | Numérique | Lien de photo par élément d'état des lieux ; fichiers via 14 si installé |
| D08 | Mouvements | Encaissements, reversements aux propriétaires |
| D09 | Opérations de masse | Appels de toutes les locations, relances de masse (`daily`) |
| D10 | Sortie | Fin de bail, retenues, restitution, fin de mandat |
| D11 | Conformité | Plafonds et délais paramétrés, séquences sans trou |
| D12 | Organisation | Cloisonnement par entité |
| D13 | Collaboration | Exclu : commentaires et tâches du noyau |
| D14 | Interopérabilité | API REST, export des listes (noyau) |
| D15 | Publication | Add-on portail |
| D16 | Recherche | Recherche par libellé dans les écrans génériques |
| D17 | Pilotage | R01–R05, 10 indicateurs |
| D18 | Exploitation | Valeurs par défaut idempotentes, tâche quotidienne |

## 5. Sous-domaines

| SD | Sous-domaine | Classes |
|---|---|---|
| SD01 | Référentiels | PropertyType, ChargeType, ReminderLevel, IndexSeries, IndexValue |
| SD02 | Patrimoine et mandats | Property, Equipment, ManagementMandate |
| SD03 | Baux | Lease, Guarantee, RentRevision |
| SD04 | Loyers et encaissements | RentCall, TenantPayment, Allocation, Reminder |
| SD05 | États des lieux | Inspection, InspectionItem |
| SD06 | Travaux et charges | Incident, ChargeExpense, ChargeSettlement |
| SD07 | Dépôt et propriétaires | DepositDeduction, OwnerStatement, OwnerStatementLine |

Test de profondeur : 24 classes, chaque sous-domaine a un référentiel ou un paramètre, un cycle complet et un rapport.
