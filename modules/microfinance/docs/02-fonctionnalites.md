# 66 Microfinance — Spécification fonctionnelle (v0.2)

Codes stables : F (fonctionnalité), RG (règle), P (paramètre, voir 03), N (notification), R (rapport).
Les règles RG01–RG14 viennent de la v0.1 ; RG15–RG37 sont nouvelles.

## 1. Arbre des fonctionnalités

| Code | Fonctionnalité | SD | Priorité | Cible |
|------|----------------|----|----------|-------|
| F01 | Gérer les sociétaires (fiche, agence, agent, secteur, dirigeant) | SD02 | Doit | MVP |
| F02 | Souscrire et rembourser les parts sociales | SD02 | Doit | MVP |
| F03 | Admettre, suspendre, réintégrer, faire sortir un sociétaire | SD02 | Doit | MVP |
| F04 | Groupes solidaires et ayants droit | SD02 | Devrait | MVP |
| F05 | Ouvrir, bloquer, réactiver, clôturer un compte d'épargne | SD03 | Doit | MVP |
| F06 | Dépôts, retraits, rupture anticipée d'un DAT | SD03 | Doit | MVP |
| F07 | Intérêts et frais mensuels de l'épargne | SD03 | Doit | MVP |
| F08 | Journées de caisse, transferts, arrêté et validation | SD04 | Doit | MVP |
| F09 | Demande de crédit, analyse de capacité, garanties, soumission | SD05, SD07 | Doit | MVP |
| F10 | Décision : délégation ou comité de crédit | SD06 | Doit | MVP |
| F11 | Décaissement (caisse ou compte), échéancier, nantissement | SD08 | Doit | MVP |
| F12 | Remboursement, pénalités, remboursement anticipé, extourne | SD08 | Doit | MVP |
| F13 | Ordres permanents | SD03, SD08 | Devrait | MVP |
| F14 | Restructuration | SD09 | Doit | MVP |
| F15 | Recouvrement : actions, promesses, réalisation des garanties | SD09, SD07 | Doit | MVP |
| F16 | Passage en perte et récupérations | SD10 | Doit | MVP |
| F17 | Arrêté mensuel des provisions | SD10 | Doit | MVP |
| F18 | Écritures comptables automatiques | SD13 | Devrait | MVP (si 25 installé) |
| F19 | Rapports R01–R10 et tableau de bord | SD11 | Doit | MVP |
| F20 | Traitement de nuit (dormance, DAT, ordres permanents, promesses, retards) | SD12 | Doit | MVP |
| F21 | Déclaration à la centrale des risques | — | Pourrait | Add-on |
| F22 | Portail sociétaire, SMS de rappel | — | Pourrait | Add-ons |

## 2. Grille des fonctionnalités standard (objets principaux)

| # | Sociétaire | Compte d'épargne | Crédit | Journée de caisse |
|---|------------|------------------|--------|-------------------|
| S01 Création | Contact, date d'adhésion ; numéro P01 | Sociétaire actif, produit ; numéro P02 | Sociétaire, produit, montant, durée ; numéro P03 | Guichet, caissier, encaisse initiale |
| S02 Modification | Libre sauf numéro, statut, parts | Seuls cotitulaire et produit à l'ouverture | Brouillon seulement (RG07) | Encaisse initiale tant qu'ouverte |
| S03 Duplication | Non (un contact = un sociétaire) | Non | Non (nouvelle demande) | Non |
| S04 Archivage | Après sortie | Après clôture | État final | Après validation |
| S05 Suppression | Interdite (archivage, T6) | Interdite | Interdite | Interdite |
| S06 Numérotation | P01 sans trou | P02 | P03 | — |
| S07 Vues | Liste filtrée par statut, agence, agent | Par sociétaire, produit, statut | Par statut, agence, agent, produit | Par guichet, date, statut |
| S08 Vues enregistrées | Socle Omni | Socle | Socle | Socle |
| S09 Recherche | Numéro, contact | Numéro | Numéro, sociétaire | Date |
| S10 Actions groupées | Non | Ordres permanents, intérêts (nuit) | Comité par séance | Non |
| S11 Import | Module 34 (import de données) | Idem | Non (reprise par script) | Non |
| S12 Export | CSV / Excel du socle ; R02 | R05 | R01, R03, R06–R09 | R04 |
| S13 Pièces jointes | Documents (14) si installé | — | Documents : dossier, titre | — |
| S14 Discussion | Socle | — | Notes du comité | — |
| S15 Historique | Journal d'audit (6) | Idem + lignes d'opération | Idem + décisions | Idem |
| S16 Activités | Tâches (12) | — | Prochaine action de recouvrement | — |
| S17 Notifications | N01 | N05 | N02–N04, N06 | N07 |
| S18 Impression | Relevé (R02) | Relevé | Offre de crédit (échéancier + TEG) | Arrêté |
| S19 Étiquettes | Secteur | — | Objet | — |
| S20 Champs personnalisés | Omni Studio | Idem | Idem | — |
| S21 Validation | Admission (RG19) | — | Soumission, délégation, comité | Validation quatre yeux (RG16) |
| S22 Multi-entité | Cloisonné (T10) | Idem | Idem | Idem |
| S23 Devise | XAF/XOF, P05 décimales | Idem | Idem | Idem |
| S24 Portail | Add-on | Add-on | Add-on | Non |
| S25 Rapports | R02, R10 | R05 | R01, R03, R06–R10 | R04 |
| S26 Tâches planifiées | — | Intérêts, dormance, DAT | Ordres permanents, retards | — |
| S27 API / événements | Oui | Oui | Oui | Oui |
| S28 MCP | Add-on MCP du module | Idem | Idem | Non |
| S29 Données personnelles | Revenu, date de naissance : sensibles | Solde : sensible | Analyse : sensible | — |
| S30 Hors-ligne | Non | Non | Non | Non (agences connectées) |
| S31 Accessibilité | Écrans génériques WCAG AA | Idem | Idem | Idem |
| S32 Type configurable | Nature (individuel, groupe, morale) | Produit d'épargne (T1) | Produit de crédit (T1) | Guichet / coffre |
| S33 Profil de métadonnées | Non (Studio) | Non | Non | Non |
| S34 Emplacement | Agence | — | Agence ; garanties déposées (référence) | Guichet |
| S35 Mouvements | — | Opérations signées | Décaissement, remboursements | Transferts de caisse (T4) |
| S36 Panier | Non | Non | Séance de comité (sélection de dossiers) | Non |
| S37 Garde-fou | Sortie seulement sans encours | Clôture sans nantissement | États finaux verrouillés | Validation unique |
| S38 Versions | — | — | Restructurations tracées | — |
| S39 Signature | Non (add-on Signature) | Non | Offre signée hors module | Non |
| S40 Interopérabilité | — | — | Centrale des risques : add-on | — |
| S41 Indexation | Secteur | — | Objet, secteur | — |
| S42 Quotas | Forfait Omni Cloud (nombre de sociétaires) | — | — | — |

## 3. Fiches détaillées

### F03 — Admettre un sociétaire
**Acteurs** : agent de crédit (crée), chef d'agence (admet). **Déclencheur** : sociétaire « Candidat ».
1. L'agent crée la fiche à partir d'un contact, choisit agence et agent ; numéro P01.
2. Le caissier encaisse les parts (F02) dans sa journée de caisse.
3. Le chef d'agence lance « Admettre ».
**Contrôles** : RG19 (pas de correspondance sur une liste de sanctions, vigilance ≥ P23, parts ≥ P11), RG34 pour un groupe (≥ P22 membres).
**Événement** : `microfinance.member.admitted`. **Droit** : `microfinance.admit_member`.
- Étant donné un candidat sans part, quand on l'admet, alors refus RG19.
- Étant donné un candidat dont le nom figure sur une liste de sanctions, quand on l'admet, alors refus RG19 et renvoi au responsable conformité.

### F03b — Sortie d'un sociétaire
« Sortir » exige un motif et la nature (démission, décès, exclusion). RG20 : aucun crédit vivant, aucune caution sur un crédit vivant, tous les comptes clos. Les parts sont remboursées en caisse (sortie d'espèces) et une ligne `refund` est créée.
- Étant donné un sociétaire avec un compte ouvert, quand il sort, alors refus RG20.

### F06 — Dépôts et retraits
Le caissier, dans sa journée ouverte (RG15), saisit le montant. Retrait : solde minimum + nantissement + frais de retrait conservés (RG02) ; DAT avant échéance refusé (RG03) sauf « rupture anticipée » qui prélève la pénalité (% des intérêts acquis) ; compte dormant : dépôts acceptés (ils réveillent le compte), retraits refusés (RG21). Espèces filtrées par le pack LBC/FT (RG05).
Extourne (RG29) : le jour même (P24), une fois, motivée, en miroir, espèces rendues par la journée.

### F08 — Journée de caisse
Ouverture (guichet, caissier, encaisse initiale ; une par guichet et par caissier). Chaque opération espèces met à jour entrées et sorties ; une sortie qui dépasse l'encaisse est refusée (RG17). Arrêté : saisie du comptage, écart = compté − attendu ; au-delà de P17 un motif est obligatoire (RG16) ; pas d'arrêté si un transfert envoyé n'est pas reçu. Validation par une autre personne que le caissier (RG16).
Transfert : la somme sort à l'envoi, entre à la réception dans la journée ouverte du guichet destinataire ; annulation possible tant que la journée émettrice est ouverte.

### F09 — Instruction d'une demande
1. Saisie (brouillon) : sociétaire actif, produit compatible (RG34), montant et durée dans les bornes (RG07), différé ≤ maximum du produit (RG18). Taux, frais et assurance (RG36) figés.
2. Analyse : recettes, charges, dépenses du ménage, autres dettes ; capacité = surplus × P14 % (RG22).
3. Garanties : type, valeur déclarée, valeur retenue après décote (RG26) ; caution ≠ emprunteur (RG27) ; épargne nantie ≤ disponible.
4. Soumission : analyse présente et première échéance ≤ capacité (si P18), garanties retenues ≥ ratio du produit (RG26), crédits en cours < P06 (RG10), exposition ≤ P15 (RG25).
- Étant donné une échéance supérieure à la capacité, quand on soumet, alors refus RG22.

### F10 — Décision
Montant ≤ P19 et sociétaire non dirigeant : approbation directe par une personne autre que le saisisseur (RG12, P07). Sinon (RG23, RG24) : décision en séance de comité ; le comité accorde au plus le montant et la durée demandés (RG35), l'approbation est alors exécutée avec les mêmes contrôles (RG09 épargne obligatoire, RG11 échéance ≤ P04 % du revenu, RG13 TEG ≤ usure). Rejet motivé : garanties levées. Clôture de séance : procès-verbal obligatoire.

### F11 — Décaissement
Échéancier selon la fréquence et le différé (RG18) ; montant net = montant − frais − assurance (RG37), versé en espèces (journée, filtrage LBC/FT) ou sur un compte d'épargne du sociétaire ; épargne nantie (garanties « épargne » puis épargne obligatoire) et enregistrée sur le crédit ; TEG recalculé à la date réelle.

### F12 — Remboursement
Imputation selon P08 sur les échéances les plus anciennes ; pénalité = reste dû × taux journalier × jours de retard ; avance sur échéances futures si P09 ; tout excédent est refusé (RG14). Canaux : espèces (journée), épargne (débit du compte), mobile money. Détail de l'imputation conservé (extourne exacte, RG29). Solde nul : crédit « Remboursé », nantissements et garanties levés.

### F13 — Ordres permanents
Chaque nuit : montant exigible (échéances échues + pénalités), dans la limite du disponible (solde − nantissement − solde minimum) (RG32).

### F14 — Restructuration
Crédit décaissé, motif, nouvelle durée ; au plus P21 fois (RG28). Les échéances payées restent ; les partiellement payées sont soldées à leur part payée ; intérêts échus impayés capitalisés (P20) ou ajoutés à la première nouvelle échéance. Le crédit est signalé « restructuré » dans les rapports et l'arrêté des provisions.

### F15 — Recouvrement
Actions (appel, SMS, visite, lettre, mise en demeure, appel de la caution, contentieux) avec résultat, promesse (date, montant) et prochaine action ; la nuit marque les promesses tenues ou non. Réalisation d'une garantie à partir de P26 jours de retard ou après passage en perte : le produit rembourse le crédit (épargne nantie débitée).

### F16 — Passage en perte
À partir de P10 jours de retard, avec motif ; nantissements levés, écriture de perte ; les garanties restent réalisables ; tout encaissement ultérieur est une récupération.

### F17 — Arrêté des provisions
Création à une date (postérieure au dernier arrêté validé), calcul : classe et provision de chaque crédit selon le barème du pack, indicateur « restructuré », PAR ; variation par rapport au dernier arrêté validé. Validation : écriture de dotation ou de reprise (RG30).

### F18 — Écritures
Pour chaque opération (dépôt, retrait, intérêts, frais, décaissement, frais de dossier, assurance, capital, intérêts, pénalités, parts, provisions, perte, récupération, transfert) : une écriture équilibrée si la comptabilité est installée et que le schéma de l'opération a ses deux comptes (RG31). Idempotente (référence source).

## 4. Catalogue des règles de gestion

| Code | Règle | Paramètres | F |
|------|-------|-----------|---|
| RG01 | Compte ouvert pour un sociétaire actif de l'entité ; cotitulaire actif et distinct ; échéance du DAT = ouverture + durée | — | F05 |
| RG02 | Retrait ≤ solde − minimum − nantissement − frais ; clôture sans nantissement, solde versé | — | F05, F06 |
| RG03 | DAT non retirable avant échéance (rupture anticipée seule) | — | F06 |
| RG04 | Compte bloqué ou clos : aucun mouvement | — | F06 |
| RG05 | Opérations espèces filtrées par le pack LBC/FT | pack | F06, F11 |
| RG06 / RG18 | Échéancier dégressif ou linéaire, par semaine, quinzaine ou mois, différé en intérêts seuls ; dernière échéance absorbe l'arrondi | P05 | F11 |
| RG07 | Montant et durée dans les bornes du produit ; demande modifiable seulement en brouillon | — | F09 |
| RG09 | Épargne obligatoire disponible à l'approbation | — | F10 |
| RG10 | Crédits en cours < P06 | P06 | F09 |
| RG11 | Échéance mensualisée ≤ P04 % du revenu déclaré | P04 | F10 |
| RG12 | Le saisisseur n'approuve pas | P07 | F10 |
| RG13 | Passage en perte à partir de P10 jours ; TEG ≤ taux d'usure (pack) | P10 | F10, F16 |
| RG14 | Imputation P08, pénalités journalières, anticipé si P09, aucun excédent | P08, P09 | F12 |
| RG15 | Opération espèces dans la journée ouverte du caissier ; une journée par guichet et par caissier | P16 | F06, F08 |
| RG16 | Écart > P17 motivé ; validation par un autre que le caissier | P17 | F08 |
| RG17 | Pas de sortie au-delà de l'encaisse ; transferts entre journées ouvertes | — | F08 |
| RG19 | Admission : listes, vigilance ≥ P23, parts ≥ P11 | P11, P12, P23 | F03 |
| RG20 | Sortie sans encours, caution ni compte ouvert ; parts remboursées ; ayants droit ≤ 100 % | — | F03, F04 |
| RG21 | Compte à vue dormant après P13 mois sans opération du client ; retrait refusé | P13 | F06, F20 |
| RG22 | Capacité = surplus × P14 % ; échéance ≤ capacité avant soumission | P14, P18 | F09 |
| RG23 | Au-delà de P19 : décision du comité | P19 | F10 |
| RG24 | Dirigeants et personnel : toujours le comité | — | F10 |
| RG25 | Exposition totale ≤ P15 | P15 | F09 |
| RG26 | Valeur retenue = valeur × (1 − décote) ; total ≥ ratio du produit ; réalisation à partir de P26 jours | P26 | F09, F15 |
| RG27 | L'emprunteur n'est pas sa propre caution | — | F09 |
| RG28 | Restructuration d'un crédit décaissé, motivée, ≤ P21 fois ; intérêts capitalisés si P20 | P20, P21 | F14 |
| RG29 | Extourne du jour (P24), unique, motivée, crédit encore en cours | P24 | F06, F12 |
| RG30 | Arrêtés en ordre chronologique, validés une fois ; variation comptabilisée | — | F17 |
| RG31 | Écriture si comptabilité installée et schéma complet ; idempotente | — | F18 |
| RG32 | Ordre permanent : exigible + pénalités, dans la limite du disponible | — | F13 |
| RG33 | DAT renouvelable : nouvelle échéance à l'échéance | — | F20 |
| RG34 | Groupe : ≥ P22 membres individuels ; produit réservé à un type d'emprunteur | P22 | F03, F09 |
| RG35 | Comité : séance ouverte, dossier soumis, montant et durée ≤ demande ; PV pour clore | — | F10 |
| RG36 | Assurance = montant × taux du produit | — | F09 |
| RG37 | Décaissement net en caisse ou sur compte actif du sociétaire | — | F11 |

## 5. Notifications (événements publiés ; règles de notification du module 30)

| Code | Événement | Destinataires conseillés |
|------|-----------|--------------------------|
| N01 | `microfinance.member.admitted` / `.left` | Agent de crédit |
| N02 | `microfinance.loan.submitted` | Chef d'agence, membres du comité |
| N03 | `microfinance.loan.approved` / `.rejected` | Agent de crédit, sociétaire (SMS par add-on) |
| N04 | `microfinance.loan.overdue` (1, 30, 90 jours) | Agent de crédit, chef d'agence |
| N05 | `microfinance.savings.dormant` | Chef d'agence |
| N06 | `microfinance.loan.rescheduled`, `.written_off` | Responsable crédit, contrôleur |
| N07 | `microfinance.cash.closed` | Chef caissier (validation) |

## 6. Rapports

| Code | Rapport | Accès |
|------|---------|-------|
| R01 | Portefeuille : encours, classe, provision par crédit, PAR | `GET /microfinance/reports/r01` |
| R02 | Position d'un sociétaire | action `position` du sociétaire |
| R03 | Balance âgée par agence, agent ou produit (`by=`), part restructurée, PAR 30 | `reports/r03`, action `aging` de l'agence |
| R04 | Journées de caisse et écarts (`start_on`, `end_on`) | `reports/r04` |
| R05 | Épargne par produit, nantie, dormante | `reports/r05` |
| R06 | Décaissements de la période par produit, secteur, sexe | `reports/r06` |
| R07 | Crédits en retard, dernière action, promesses non tenues | `reports/r07` |
| R08 | Concentration : 20 plus gros encours et leur part | `reports/r08` |
| R09 | Crédits aux dirigeants et au personnel | `reports/r09` |
| R10 | État réglementaire périodique | `reports/r10` |

Tableau de bord : sociétaires actifs, part des femmes, encours d'épargne et de crédit, PAR 30, capital échu impayé, demandes à instruire, crédits restructurés, promesses non tenues, comptes dormants, caisses à valider.

## 7. Droits par défaut

| Action | Caissier | Chef caissier | Agent de crédit | Comité | Chef d'agence | Conformité | Comptable | Admin |
|--------|----------|---------------|-----------------|--------|---------------|------------|-----------|-------|
| Créer sociétaire, compte | ✓ | ✓ | ✓ | — | ✓ | — | — | ✓ |
| Admettre / sortir (`admit_member`) | — | — | — | — | ✓ | — | — | ✓ |
| Dépôt, retrait (`post_savings`) | ✓ | ✓ | — | — | ✓ | — | — | — |
| Journée de caisse (`operate_cash`) | ✓ | ✓ | — | — | — | — | — | — |
| Valider la caisse (`validate_cash`) | — | ✓ | — | — | ✓ | — | — | — |
| Extourner (`reverse_operation`) | — | ✓ | — | — | ✓ | — | — | — |
| Saisir, soumettre un crédit | — | — | ✓ | — | ✓ | — | — | — |
| Approuver, décider (`approve_loan`) | — | — | — | ✓ | ✓ | — | — | — |
| Décaisser (`disburse_loan`) | ✓ | ✓ | — | — | ✓ | — | — | — |
| Rembourser (`repay_loan`) | ✓ | ✓ | ✓ | — | ✓ | — | — | — |
| Restructurer, passer en perte | — | — | — | ✓ | ✓ | — | — | — |
| Garanties (`manage_guarantee`) | — | — | ✓ | — | ✓ | — | — | — |
| Provisions (`validate_provisions`) | — | — | — | — | — | — | ✓ | ✓ |
| Rapports (`view_reports`) | — | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Configuration (`admin`) | — | — | — | — | — | — | — | ✓ |

Séparations imposées : saisisseur ≠ approbateur (RG12), caissier ≠ validateur de sa caisse (RG16).
