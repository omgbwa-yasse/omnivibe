# 98 Transfert d'argent et change — Référentiel métier (v0.2)

## 1. Normes et cadre réglementaire

| Zone | Texte | Ce qu'il impose |
|------|-------|-----------------|
| CEMAC | Règlement relatif à la réglementation des changes dans la CEMAC (2018) et textes BEAC d'application | Agrément des bureaux de change et des sous-agents de transfert, cours affichés, bordereau par opération, déclaration périodique des opérations de change à la BEAC |
| UMOA | Règlement relatif aux relations financières extérieures des États membres de l'UEMOA et instructions BCEAO | Mêmes obligations pour les agréés de change manuel et les sous-agents |
| CEMAC / UMOA | Règlement CEMAC LBC/FT (2016), loi uniforme LBC/FT UMOA ; recommandations 10, 14, 16 et 20 du GAFI | Identification de l'expéditeur et du bénéficiaire, informations qui accompagnent le virement (R16), surveillance des agents (R14), déclaration de soupçon, conservation 10 ans |
| International | Principes généraux des envois de fonds internationaux (CPMI–Banque mondiale) | Transparence des frais et du taux, protection du client, délai de mise à disposition |

### Matrice de conformité

| Norme | Élément | Couverture | Champ, fonction ou exclusion |
|-------|---------|------------|------------------------------|
| Change | Cours affichés, marges | Oui | `ExchangeRate` publié (RG03, RG14) |
| Change | Bordereau numéroté par opération | Oui | `Exchange.number` (P09), RG11 |
| Change | Devises autorisées, plafonds par opération | Oui | `Currency` (RG15) |
| Change | Pièce d'identité au-delà d'un seuil | Oui | `Exchange.id_document_*`, RG12 |
| Change | Déclaration périodique à la banque centrale | Oui | R05 (export du relevé) ; format de télé-déclaration exclu (propre à chaque banque centrale) |
| Agrément | Agents et sous-agents identifiés, agrément, contrat | Oui | `Agent` (numéro d'agrément, dates de contrat, cycle actif / suspendu / résilié) |
| GAFI R16 | Nom, numéro de compte ou référence, adresse ou pièce de l'expéditeur ; nom du bénéficiaire | Oui | `Transfer.sender` (contact + vigilance), `receiver_*` |
| GAFI R14 | Liste à jour des agents, surveillance | Oui | `Agent`, R07 activité des agents |
| GAFI R10 | Vigilance clientèle | Oui | pack `compliance_aml` (RG05) |
| GAFI R20 | Déclaration de soupçon | Oui | pack : alertes, revue, déclaration ; `Transfer` en attente (RG06) |
| GAFI | Conservation des pièces | Oui | Archivage (T6) ; aucune suppression |
| CPMI | Frais et taux annoncés avant l'envoi | Oui | action `quote` (devis), reçu `send` |
| CPMI | Remboursement si non payé | Oui | Expiration après P10 jours (RG19), annulation (RG10) |

## 2. Logiciels de référence

| Fonctionnalité | Réseaux de transfert du marché (interfaces agent) | Logiciels de bureau de change | Décision |
|----------------|---------------------------------------------------|-------------------------------|----------|
| Devis avant envoi | Oui | — | Retenu (`quote`) |
| Bénéficiaires favoris de l'expéditeur | Oui | — | Retenu (`SavedReceiver`) |
| Modification du bénéficiaire | Oui (frais) | — | Retenu (`TransferAmendment`, validée) |
| Expiration et remboursement | Oui | — | Retenu (RG19) |
| Paiement en espèces, mobile money, compte | Oui | — | Retenu (mode de paiement), intégration des opérateurs en add-on |
| Journal du fonds de caisse | Oui | Oui | Retenu (`FloatMovement`) |
| Approvisionnement des agents | Oui | — | Retenu (`FloatRequest`) |
| Arrêté de caisse multi-devises | — | Oui | Retenu (`TillCount`) |
| Relevé de commissions | Oui | — | Retenu (`CommissionStatement`) |
| Règlement avec les correspondants | Oui | — | Retenu (`Correspondent`, `Settlement`) |
| Liaison temps réel avec un réseau international | Oui | — | Écarté : add-on par réseau |

## 3. Glossaire

| Terme | Nom technique |
|-------|---------------|
| Point de service, sous-agent | `Agent` |
| Correspondant (réseau ou partenaire payeur étranger) | `Correspondent` |
| Fonds de caisse (par devise) | `Float` |
| Mouvement du fonds de caisse | `FloatMovement` |
| Demande d'approvisionnement ou de dégagement | `FloatRequest` |
| Arrêté de caisse | `TillCount` |
| Devise traitée | `Currency` |
| Motif d'envoi | `TransferPurpose` |
| Type de pièce d'identité | `IdDocumentType` |
| Corridor, grille de frais | `Corridor`, `FeeBand` |
| Cours | `ExchangeRate` |
| Transfert (MTCN) | `Transfer` |
| Modification du bénéficiaire | `TransferAmendment` |
| Tentative de paiement | `PayoutAttempt` |
| Bénéficiaire favori | `SavedReceiver` |
| Bordereau de change | `Exchange` |
| Relevé de commissions | `CommissionStatement`, `CommissionLine` |
| Règlement avec un correspondant | `Settlement` |

## 4. Liste de profondeur

| # | Couverture |
|---|------------|
| D01 Référentiels | Devises, motifs, pièces d'identité, corridors, grilles, correspondants |
| D02 Types | Type d'agent (agence propre, sous-agent), mode de paiement |
| D03 Métadonnées | Exclu (Omni Studio) |
| D04 Entrée | Devis, envoi, opération de change |
| D05 Vie | Gel conformité, modification du bénéficiaire, libération |
| D06 Physique | Espèces par devise : fonds de caisse, arrêtés |
| D07 Numérique | Reçus imprimés par le socle ; pièces scannées via Documents (14) |
| D08 Mouvements | Journal du fonds, approvisionnements, règlements |
| D09 Masse | Expiration de nuit, relevés de commissions par période |
| D10 Sortie | Paiement, annulation, rejet, expiration avec remboursement |
| D11 Conformité | Pack LBC/FT, limites jour et mois, tentatives tracées, agrément des agents |
| D12 Organisation | Agents rattachés à un agent principal, cloisonnement par entité |
| D13 Collaboration | Revue conformité (pack) |
| D14 Interopérabilité | Module 28 (paiements), relevés exportables ; réseaux internationaux en add-on |
| D15 Publication | Suivi public du statut d'un transfert : add-on |
| D16 Recherche | MTCN, expéditeur, bénéficiaire, téléphone |
| D17 Pilotage | R01–R08, tableau de bord |
| D18 Exploitation | Tâche de nuit (expiration, alertes de fonds), valeurs par défaut |

## 5. Sous-domaines

| SD | Sous-domaine | Objets |
|----|--------------|--------|
| SD01 | Référentiels | Currency, TransferPurpose, IdDocumentType |
| SD02 | Réseau | Agent, Correspondent |
| SD03 | Liquidité | Float, FloatMovement, FloatRequest, TillCount |
| SD04 | Tarifs et cours | Corridor, FeeBand, ExchangeRate |
| SD05 | Transferts | Transfer, TransferAmendment, PayoutAttempt, SavedReceiver |
| SD06 | Change manuel | Exchange |
| SD07 | Commissions et règlements | CommissionStatement, CommissionLine, Settlement |
| SD08 | Pilotage | Rapports R01–R08 |

## 6. Test de profondeur

- [x] D01–D18 couvertes ou exclues avec raison.
- [x] Chaque sous-domaine a un référentiel, un cycle de vie et un rapport.
- [x] Matrice de conformité sans trou (une exclusion justifiée : le format de télé-déclaration).
- [x] 20 classes : le domaine est plus étroit que la microfinance (pas de crédit ni d'épargne), ce qui justifie le bas de la fourchette.
