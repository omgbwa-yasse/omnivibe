# 66 Microfinance — Référentiel métier, normes et sous-domaines

Version 0.2.0 — 22/12/2026. Remplace le périmètre « 7 classes » de la v0.1 par un domaine complet.

## 1. Normes et cadre réglementaire

| Zone | Texte | Ce qu'il impose au logiciel |
|------|-------|-----------------------------|
| CEMAC | Règlement n° 01/17/CEMAC/UMAC/COBAC relatif à l'activité de microfinance, et règlements COBAC EMF (normes prudentielles, classement et provisionnement des créances) | Catégories d'EMF, sociétaires, parts sociales, classement des créances, provisions, limites de concentration, crédits aux dirigeants |
| UMOA | Loi portant réglementation des SFD et instructions BCEAO (règles prudentielles, classement des créances) | Idem, états périodiques à la BCEAO |
| UMOA | Référentiel comptable spécifique des SFD (RCSFD) | Plan de comptes des SFD : la correspondance opération → comptes est paramétrable (SD13) |
| CEMAC | Plan comptable des EMF | Idem |
| CEMAC / UMOA | Réglementation du TEG et de l'usure | TEG calculé, comparé au taux d'usure (pack compliance_finance) |
| CEMAC / UMOA | Règlement CEMAC LBC/FT de 2016, loi uniforme LBC/FT UMOA ; recommandations du GAFI | Vigilance clientèle, filtrage des listes, seuils espèces, déclaration de soupçon (pack compliance_aml) |
| International | Principes de protection des clients (Client Protection Principles, CERISE / SPI4) | Transparence du coût total (TEG et échéancier remis avant signature), prévention du surendettement (capacité de remboursement), traitement équitable du recouvrement |

### Matrice de conformité

| Norme | Élément | Couverture | Champ, fonction ou exclusion |
|-------|---------|------------|------------------------------|
| Règl. EMF | Sociétaire, admission, parts sociales | Oui | `Member` (cycle candidat → actif → sorti), `ShareTransaction`, P11 parts minimales |
| Règl. EMF | Sortie du sociétaire, remboursement des parts | Oui | transition `leave`, RG20 (aucun encours), `ShareTransaction(kind=refund)` |
| Règl. EMF | Crédits aux dirigeants, administrateurs, personnel | Oui | `Member.is_insider`, RG24 (comité obligatoire), R09 |
| Règl. EMF | Division des risques (concentration) | Oui | P15 plafond par emprunteur, RG25, R08 |
| COBAC / BCEAO | Classement des créances par ancienneté d'impayé | Oui | pack `classify_loan`, `ProvisionRun` / `ProvisionLine` |
| COBAC / BCEAO | Provisionnement | Oui | `ProvisionRun`, écritures dotation / reprise (SD13) |
| COBAC / BCEAO | Créances restructurées suivies à part | Oui | `Rescheduling`, `Loan.restructured_count`, colonne R03 |
| COBAC / BCEAO | Passage en perte, récupérations après perte | Oui | transition `write_off` (RG13), remboursement `kind=recovery` |
| COBAC / BCEAO | Ratios de solvabilité et de liquidité | Partiel | Calcul dans le pack (`prudential_ratios`) ; fonds propres saisis par la comptabilité, hors module |
| COBAC / BCEAO | États périodiques | Oui | R10 état réglementaire (sociétaires, épargne, crédit, PAR, provisions) |
| COBAC / BCEAO | Centrale des risques / bureau d'information sur le crédit | Exclu v0.2 | Format d'échange propre à chaque banque centrale : add-on « Déclaration centrale des risques » |
| RCSFD / PCEMF | Comptabilisation des opérations | Oui | `AccountingRule` (opération → journal, débit, crédit), `accounting.post_entry` |
| RCSFD | Intérêts courus non échus | Exclu v0.2 | Intérêts constatés à l'encaissement ; courus en add-on comptable |
| TEG / usure | Calcul et plafond | Oui | `Loan.effective_rate`, pack `check_usury` (RG13 pack) |
| LBC/FT | Vigilance avant opération espèces | Oui | `aml.check_operation` sur dépôts, retraits, décaissements (RG05) |
| LBC/FT | Vigilance à l'admission | Oui | RG19 : filtrage des listes et niveau de vigilance exigé avant admission |
| Protection des clients | Coût total remis avant signature | Oui | action `schedule` (échéancier + TEG), modèle `loan_offer` |
| Protection des clients | Capacité de remboursement | Oui | `CreditAnalysis`, RG11 / RG22 |
| Protection des clients | Recouvrement tracé et proportionné | Oui | `RecoveryAction` (nature, date, résultat, promesse) |

## 2. Logiciels de référence

| Fonctionnalité | Apache Fineract / Mifos X | Musoni | Décision |
|----------------|---------------------------|--------|----------|
| Clients, groupes, centres | Oui | Oui | Retenu : `Member` (individuel, groupe, personne morale) + `GroupMembership` ; centres → agences (`Branch`) |
| Produits d'épargne à vue et à terme, dormance | Oui | Oui | Retenu, avec renouvellement automatique des DAT |
| Produits de crédit, fréquences, différé | Oui | Oui | Retenu : hebdomadaire, quinzaine, mensuel ; différé en capital |
| Échéancier dégressif / linéaire | Oui | Oui | Retenu |
| Comité de crédit | Partiel | Oui | Retenu : séances et décisions, délégation par montant |
| Caisse (guichet, journée, écart) | Partiel (teller) | Oui | Retenu : guichets, journées de caisse, approvisionnements |
| Ordres permanents | Oui | Oui | Retenu : prélèvement des échéances sur l'épargne |
| Restructuration | Oui | Oui | Retenu |
| Recouvrement | Partiel | Oui | Retenu : actions et promesses |
| Provisions et classement | Oui (paramétrable) | Oui | Retenu via le pack |
| Comptabilité intégrée | Oui | Oui | Retenu via le module 25 |
| SMS, mobile banking, portail client | Oui | Oui | Écarté v0.2 : add-ons (SMS par module 30 Notifications) |
| Assurance-crédit | Partiel | Oui | Retenu : prime calculée et prélevée au décaissement |
| Scoring automatique | Non | Partiel | Écarté : la capacité de remboursement est calculée, le score reste humain |

## 3. Glossaire

| Terme | Définition | Nom technique |
|-------|-----------|---------------|
| Agence / point de service | Lieu où l'EMF reçoit ses sociétaires | `Branch` |
| Sociétaire | Personne (physique, groupe solidaire, morale) admise dans l'EMF | `Member` |
| Part sociale | Fraction du capital souscrite par le sociétaire | `ShareTransaction` |
| Ayant droit | Bénéficiaire des avoirs au décès | `Beneficiary` |
| Groupe solidaire | Sociétaires qui se portent caution mutuelle | `Member(kind=group)` + `GroupMembership` |
| Secteur d'activité | Nomenclature des activités financées | `EconomicSector` |
| Objet du crédit | Usage déclaré du crédit | `LoanPurpose` |
| Compte d'épargne / DAT | Dépôt à vue ou à terme | `SavingsAccount` |
| Compte dormant | Compte sans mouvement du client depuis P13 mois | `SavingsAccount.status = dormant` |
| Ordre permanent | Prélèvement automatique des échéances sur l'épargne | `StandingOrder` |
| Guichet / caisse | Poste d'encaissement d'une agence | `CashDesk` |
| Journée de caisse | Ouverture, opérations et arrêté d'un guichet par un caissier | `CashSession` |
| Approvisionnement / dégagement | Transfert d'espèces entre caisses ou coffre | `CashTransfer` |
| Dossier de crédit | Demande, analyse, décision, décaissement | `Loan` |
| Analyse de capacité | Revenus, charges, capacité de remboursement | `CreditAnalysis` |
| Comité de crédit | Instance qui décide au-delà de la délégation | `CommitteeSession`, `CommitteeDecision` |
| Type de garantie | Nature et décote d'une garantie | `GuaranteeType` |
| Restructuration | Nouvel échéancier d'un crédit en difficulté | `Rescheduling` |
| Action de recouvrement | Relance, visite, mise en demeure, contentieux | `RecoveryAction` |
| Arrêté des provisions | Classement mensuel du portefeuille et provisions | `ProvisionRun`, `ProvisionLine` |
| Schéma comptable | Opération → journal et comptes | `AccountingRule` |

## 4. Liste de profondeur

| # | Dimension | Couverture |
|---|-----------|------------|
| D01 | Référentiels | SD01 : agences, secteurs, objets, types de garantie, schémas comptables, produits |
| D02 | Types configurables | Produits d'épargne et de crédit (T1), types de garantie |
| D03 | Métadonnées | Exclu : champs personnalisés par Omni Studio (81) |
| D04 | Entrée | Admission des sociétaires, ouverture de comptes, demandes de crédit, import des sociétaires |
| D05 | Vie | Dépôts, retraits, remboursements, restructurations, ordres permanents |
| D06 | Physique | Espèces : guichets, journées, transferts ; garanties physiques (dépôt du titre) |
| D07 | Numérique | Pièces (CNI, titre foncier) dans Documents si installé ; hors module |
| D08 | Mouvements | Transferts de caisse, mainlevée et réalisation des garanties |
| D09 | Opérations de masse | Décisions de comité par séance ; ordres permanents et dormance en traitement de nuit |
| D10 | Sortie | Sortie du sociétaire, clôture de compte, solde ou passage en perte du crédit |
| D11 | Conformité | Packs prudentiel et LBC/FT ; quatre yeux ; dirigeants ; concentration |
| D12 | Organisation | Agences, agent de crédit attitré, cloisonnement par entité |
| D13 | Collaboration | Comité de crédit ; notes d'analyse |
| D14 | Interopérabilité | Écritures vers la comptabilité ; export CSV des rapports ; centrale des risques exclue (add-on) |
| D15 | Publication | Exclu v0.2 : portail sociétaire (add-on) |
| D16 | Recherche | Recherche par numéro, sociétaire, agence, statut |
| D17 | Pilotage | Tableau de bord et rapports R01–R10 |
| D18 | Exploitation | Valeurs par défaut idempotentes, traitement de nuit, journal d'audit |

## 5. Carte des sous-domaines

| SD | Sous-domaine | Objets | Fonctions clés | Liens |
|----|--------------|--------|----------------|-------|
| SD01 | Référentiels | Branch, EconomicSector, LoanPurpose, GuaranteeType, AccountingRule | Listes livrées par défaut, archivage | Tous |
| SD02 | Sociétaires | Member, GroupMembership, Beneficiary, ShareTransaction | Admission (KYC, parts), suspension, sortie | Contacts (9), pack LBC/FT |
| SD03 | Épargne | SavingsProduct, SavingsAccount, SavingsTransaction, StandingOrder | Dépôts, retraits, intérêts, frais, dormance, DAT, extourne | SD04, SD13 |
| SD04 | Caisse | CashDesk, CashSession, CashTransfer | Ouverture, arrêté, écart, validation, approvisionnement | SD03, SD08 |
| SD05 | Instruction du crédit | LoanProduct, Loan, CreditAnalysis | Demande, analyse de capacité, soumission | SD02 |
| SD06 | Décision | CommitteeSession, CommitteeDecision | Délégation, comité, quatre yeux, dirigeants | SD05 |
| SD07 | Garanties | Guarantee, GuaranteeType | Décote, nantissement de l'épargne, mainlevée, réalisation | SD03, SD05 |
| SD08 | Décaissement et remboursement | Installment, Repayment | Échéancier, assurance, frais, imputation, pénalités, extourne | SD04, SD13 |
| SD09 | Restructuration et recouvrement | Rescheduling, RecoveryAction | Nouvel échéancier, relances, promesses | SD08 |
| SD10 | Portefeuille et provisions | ProvisionRun, ProvisionLine | Classement, dotation / reprise, passage en perte | Pack prudentiel, SD13 |
| SD11 | Pilotage | (rapports) | R01–R10, tableau de bord | Tous |
| SD12 | Exploitation | (tâches) | Intérêts mensuels, dormance, ordres permanents, échéances des DAT | SD03, SD08 |
| SD13 | Comptabilisation | AccountingRule | Écriture par opération si la comptabilité est installée | Comptabilité (25) |

## 6. Test de profondeur

- [x] D01–D18 couvertes ou exclues avec raison.
- [x] Chaque sous-domaine : référentiel ou paramètre, cycle de vie, rapport ou export.
- [x] Matrice de conformité sans élément sans décision (2 exclusions justifiées, 1 partiel).
- [x] Comparaison : manques (SMS, portail, mobile) justifiés et renvoyés en add-ons.
- [x] 30 classes (contre 9 en v0.1).
