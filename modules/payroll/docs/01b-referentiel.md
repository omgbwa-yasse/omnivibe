# 32 Paie — Étape 1b : référentiel métier, normes et sous-domaines

Statut : **proposé** (21/12/2026). Entrée : `01-cadrage.md`. Pack pays : add-on obligatoire `payroll_cm`.

Principe directeur (décision 1 du cadrage) : `payroll` est un **moteur générique** (variables, rubriques, formules, barèmes datés, ordre de calcul). Aucune règle nationale n'est dans son code. Tout ce qui est camerounais (CNPS, IRPP, CAC, CFC, FNE, RAV, TDL, DIPE) est une **donnée datée et sourcée** livrée par `payroll_cm`.

---

## 1. Normes, lois et référentiels

### 1.1 Liste

| Réf. | Texte | Portée pour la paie |
|------|-------|---------------------|
| L1 | Code du travail, loi n° 92/007 du 14/08/1992 (titre IV, salaire : art. 61 à 75) | Salaire minimum, paiement mensuel, bulletin obligatoire, mentions, prescription, retenues autorisées, privilège des salaires |
| L2 | Décret fixant le **SMIG** (dernier décret en vigueur) | Contrôle bloquant « salaire ≥ SMIG » |
| L3 | Conventions collectives (par branche) | Grilles catégorie × échelon, primes conventionnelles (ancienneté, transport, logement), délais de préavis. Données client ou add-on, pas pack |
| L4 | Code de sécurité sociale, ordonnance 73/17 et décrets CNPS ; **décret de 2016** relevant le plafond à 750 000 FCFA par mois | Branches pension (PVID), prestations familiales, accidents du travail ; assiettes plafonnées ; immatriculation |
| L5 | **Code général des impôts** (IRPP sur traitements et salaires, CAC, CFC, FNE, TDL), loi de finances annuelle | Assiette imposable, abattement de 30 %, déduction de 500 000 par an, barème progressif, seuil de non-retenue, centimes additionnels communaux |
| L6 | Redevance audiovisuelle (RAV) | Retenue mensuelle par tranche de salaire |
| L7 | **DIPE** (Déclaration des impôts et des cotisations sociales du personnel employé), télédéclaration DGI / CNPS | Déclaration mensuelle unique : impôts retenus et cotisations ; échéance le 15 du mois suivant |
| L8 | Acte uniforme OHADA, **SYSCOHADA révisé** | Comptes 42 Personnel, 43 Organismes sociaux, 447 État impôts retenus, 66 Charges de personnel : schéma livré pour l'add-on `payroll_accounting_link` |
| L9 | Loi n° 2024/017 sur la protection des données personnelles | Salaires = données sensibles : accès restreint, journalisation, conservation limitée |
| L10 | Obligations de conservation : livre de paie et doubles des bulletins (droit du travail), pièces comptables (10 ans, OHADA) | Paramètre de conservation, interdiction de purge avant terme |
| N1 | ISO 4217 (XAF) ; règles d'arrondi au franc | Montants `Decimal`, arrondi par rubrique |
| N2 | CSV et Excel ; PDF/A pour l'archivage des bulletins | Exports, bulletin à valeur probante |

### 1.2 Matrice de conformité

| Réf. | Élément | Couverture | Champ, fonction ou exclusion justifiée |
|------|---------|------------|----------------------------------------|
| L1 | Bulletin remis à chaque paie | Oui | `Payslip` PDF, numéro sans trou par entité et année |
| L1 | Mentions obligatoires : employeur et n° CNPS, salarié et n° CNPS, catégorie, période, heures, éléments bruts, retenues, net, date de paiement | Oui | Modèle de bulletin du pack ; contrôle C « mentions complètes » |
| L1 | Interdiction de mentionner les absences pour activité syndicale ou de grève sur le bulletin | Oui | Rubrique « non imprimable » (`print=False`) |
| L1 | Retenues sur salaire limitées (quotité saisissable) | Oui | Plafond de retenue paramétrable par le pack (barème daté), contrôle bloquant |
| L1 | Prescription des salaires | Oui | Conservation P (≥ durée légale), rappels possibles sur périodes passées |
| L1 | Paiement mensuel | Oui | Période = mois (H1) |
| L2 | SMIG | Oui | Constante datée du pack, contrôle bloquant (temps plein proratisé) |
| L3 | Grilles conventionnelles | Oui | `SalaryGrid` (catégorie × échelon → montant) ; le pack peut en livrer, le client les saisit |
| L4 | Pension : part salariale et patronale, plafond | Oui | Rubriques système du pack, assiette plafonnée par une **constante datée** |
| L4 | Prestations familiales (patronal), taux selon le régime (général, agricole, enseignement privé) | Oui | Taux par **régime de l'entité** (variable du pack) |
| L4 | Accidents du travail : taux selon la classe de risque de l'employeur | Oui | Taux = paramètre d'entité (classe de risque), barème du pack |
| L4 | Immatriculation CNPS du salarié | Oui | Lu dans `hr` (identifiant) ; contrôle non bloquant si absent |
| L5 | Salaire brut taxable, exclusions (frais remboursés, certaines indemnités) | Oui | Drapeaux d'assiette par rubrique (`bases`) |
| L5 | Abattement de 30 %, déduction annuelle de 500 000, cotisations de pension déduites | Oui | Formule IRPP du pack |
| L5 | Barème progressif annuel, ramené au mois | Oui | `Scale` (tranches datées) + formule d'annualisation |
| L5 | CAC 10 % de l'IRPP | Oui | Rubrique dépendante (calcul ordonné) ⚠ méthode à confirmer |
| L5 | Seuil de non-retenue (62 000 FCFA par mois) | Oui | Constante datée ⚠ |
| L5 | CFC salarial et patronal, FNE patronal | Oui | Rubriques système |
| L5 | TDL par tranches | Oui | `Scale` ⚠ tranches à confirmer |
| L6 | RAV par tranches | Oui | `Scale` ⚠ tranches à confirmer |
| L5 | Régimes particuliers (indemnités de départ à la retraite, avantages en nature évalués forfaitairement) | Oui | Rubriques et constantes du pack (barème avantages en nature) |
| L7 | DIPE mensuelle : contenu, format de télédéclaration | Partiel | État DIPE (montants par salarié) + export CSV ; **format de fichier officiel à obtenir** (⚠). Télétransmission directe : hors MVP |
| L7 | Déclaration annuelle des salaires | Oui | Récapitulatif annuel par salarié (rapport) |
| L8 | Écritures de paie | Add-on | `payroll_accounting_link` (schéma de comptes par rubrique livré ici, en données) |
| L9 | Accès restreint, masquage, journal | Oui | Droits `payroll.*`, aucun montant hors périmètre, audit de chaque consultation de bulletin |
| L10 | Conservation et non-purge | Oui | Paramètre, garde-fou sur période close |
| N2 | Bulletin PDF/A, CSV, Excel | Oui (PDF simple au MVP, PDF/A si le module 121 le fournit) | — |

---

## 2. Logiciels de référence

| Fonction | Sage Paie (Afrique) |   Payroll (+ localisations) | SAP SuccessFactors Employee Central Payroll | Décision Omni |
|----------|--------------------|-------------------------------|-------------------------------------------|---------------|
| Rubriques paramétrables, formules | Oui (constantes, rubriques, bulletins modèles) | Règles salariales Python | Schémas et règles | **Retenue**, formules déclaratives sûres (pas de code exécuté) |
| Profils / bulletins modèles par catégorie | Oui | Structures salariales | Oui | **Retenue** (`PayProfile`) |
| Constantes et barèmes datés | Oui | Paramètres de règle datés | Oui | **Retenue**, avec source réglementaire obligatoire |
| Rappels rétroactifs | Oui | Limité | Oui (recalcul rétro) | **Retenue** : rappel calculé par différence, porté sur la période ouverte |
| Simulation / calcul inversé (net → brut) | Oui | Non | Oui | **Retenue** simulation ; net → brut **Devrait** |
| Contrôles avant clôture | Oui | Peu | Oui | **Améliorée** : contrôles bloquants codifiés, écart vs mois précédent |
| DIPE / déclarations locales | Oui (Afrique) | Selon localisation | Non | **Retenue** via pack |
| Solde de tout compte | Oui | Partiel | Oui | **Retenue**, déclenché par la sortie RH |
| Prêts et avances | Oui | Add-on | Oui | Add-on `payroll_loans` |
| Virements | Oui | Oui | Oui | Add-on `payroll_bank_transfer` (Mobile Money inclus) |
| Comptabilisation | Oui | Oui | Oui | Add-on `payroll_accounting_link` |
| Bulletin en ligne | Sage portail | Portail | Oui | Add-on `payroll_portal` |
| Multi-pays dans une entité | Non | Oui | Oui | **Écartée** (H2) |

---

## 3. Glossaire métier

| Terme | Définition | Nom technique |
|-------|-----------|---------------|
| Rubrique | Ligne de bulletin : gain, retenue, cotisation, base, information | `PayItem` |
| Nature de rubrique | Gain, retenue, cotisation salariale/patronale, base, cumul, information | `PayItem.kind` |
| Assiette | Somme de rubriques servant de base (brut, cotisable CNPS, imposable) | `Base` |
| Constante | Valeur datée (SMIG, plafond, taux) | `Constant`, `ConstantValue` |
| Barème | Table par tranches datée (IRPP, TDL, RAV, avantages en nature) | `Scale`, `ScaleBracket` |
| Version de rubrique | Définition datée d'une rubrique (formule, taux, assiette) | `PayItemVersion` |
| Profil de paie | Ensemble ordonné de rubriques pour une population | `PayProfile`, `PayProfileItem` |
| Grille salariale | Catégorie × échelon → salaire de base | `SalaryGrid`, `GridCell` |
| Élément fixe | Montant récurrent de l'employé (base, primes contractuelles) | `FixedElement` |
| Élément variable | Saisie de la période (prime, heures, absence, avance) | `VariableElement` |
| Lot d'import | Fichier d'éléments variables importé | `VariableBatch` |
| Période de paie | Mois de paie d'une entité | `PayPeriod` |
| Campagne / calcul | Exécution du calcul pour une population | `PayRun` |
| Bulletin | Résultat par employé et période | `Payslip` |
| Ligne de bulletin | Rubrique calculée : base, taux, montant salarial, patronal | `PayslipLine` |
| Cumuls | Totaux annuels par rubrique (pour IRPP annualisé, plafonds) | `Accumulator` |
| Rappel | Différence recalculée d'une période close, portée sur la période ouverte | `Recall` |
| Contrôle | Anomalie avant validation (net négatif, < SMIG, écart) | `PayCheck`, `PayAnomaly` |
| Solde de tout compte | Bulletin de sortie (préavis, congés, indemnités) | `Payslip(type=final)` |
| Livre de paie | Registre des bulletins d'une période | rapport `ledger` |
| État de cotisations / déclaration | Document dû à un organisme (DIPE) | `Declaration`, `DeclarationLine` |
| Organisme | CNPS, DGI, commune… | `Agency` |
| Schéma comptable | Rubrique → comptes débit / crédit | `AccountingMap` (lu par l'add-on) |
| Mode de paiement | Virement, Mobile Money, espèces, chèque | `PaymentMethod` (lu depuis `hr` si présent) |

---

## 4. Liste de profondeur

| # | Dimension | Couverture |
|---|-----------|-----------|
| D01 | Référentiels | SD01 (rubriques, assiettes), SD02 (constantes, barèmes), SD03 (profils, grilles), SD10 (organismes) |
| D02 | Types configurables | Nature de rubrique, type de bulletin (normal, rappel, solde, simulation), profil de paie (T1) |
| D03 | Métadonnées | **Exclu** : les éléments propres au client sont des rubriques et variables, pas des métadonnées libres |
| D04 | Entrée | SD04 éléments fixes (du contrat `hr`), SD05 variables (saisie, import, flux de 33 et 78) |
| D05 | Vie | SD06 calcul, recalcul, simulation, validation ; versions de rubriques datées |
| D06 | Physique | **Exclu** : pas d'objet physique (bulletin papier = impression) |
| D07 | Numérique | Bulletin PDF stocké protégé (T12), empreinte à la clôture |
| D08 | Mouvements | Rappels et régularisations (SD08) ; paiements (add-on) |
| D09 | Opérations de masse | Calcul par lot, validation et diffusion groupées, import d'éléments |
| D10 | Sortie | Clôture de période (SD07), solde de tout compte (SD09), archivage |
| D11 | Conformité | Pack daté et sourcé, SMIG, quotité saisissable, DIPE, conservation, données sensibles |
| D12 | Organisation | Cloisonnement entité ; périmètre unité pour le gestionnaire ; séparation calcul / validation (SoD) |
| D13 | Collaboration | Circuit calcul → contrôle → validation → clôture ; commentaires sur anomalies |
| D14 | Interopérabilité | Import CSV des variables, exports CSV/Excel, DIPE (CSV, format officiel à venir), événements pour comptabilité et virements |
| D15 | Publication | Bulletins employé via add-on `payroll_portal` |
| D16 | Recherche et IA | Recherche par employé et période ; IA **exclue** du MVP (aucune décision de paie automatisée) |
| D17 | Pilotage | Masse salariale, charges patronales, effectif payé, écarts mois à mois, coût par unité |
| D18 | Exploitation | Défauts idempotents (T11), purge selon conservation, calcul asynchrone (Celery), journaux |

---

## 5. Carte des sous-domaines

| SD | Sous-domaine | Objets | Fonctions et règles clés |
|----|--------------|--------|--------------------------|
| SD01 | Rubriques et assiettes | `PayItem`, `PayItemVersion`, `Base`, `BaseMember` | Nature, ordre de calcul, formule déclarative (base × taux, montant, barème, expression limitée), arrondi, imprimable, assiettes d'appartenance ; versions datées ; rubriques système non supprimables (T6) |
| SD02 | Constantes et barèmes | `Constant`, `ConstantValue`, `Scale`, `ScaleBracket` | Valeur à une date, source réglementaire obligatoire, chevauchement interdit |
| SD03 | Profils et grilles | `PayProfile`, `PayProfileItem`, `SalaryGrid`, `GridCell` | Profil par catégorie, rubriques ajoutées / exclues ; base issue de la grille ou du contrat |
| SD04 | Dossier de paie de l'employé | `PayrollFile` (profil, mode de paiement, régime fiscal, n° CNPS lu dans `hr`), `FixedElement` | Lecture du contrat via `hr.interface.situation` ; éléments récurrents datés |
| SD05 | Éléments variables | `VariableElement`, `VariableBatch` | Saisie, import avec simulation, reprise automatique des heures sup., nuits et absences validées (33, 78) |
| SD06 | Calcul | `PayPeriod`, `PayRun`, `Payslip`, `PayslipLine`, `Accumulator` | Calcul ordonné et explicable ligne à ligne, prorata d'entrée/sortie, cumuls annuels, simulation sans écriture, recalcul idempotent |
| SD07 | Contrôle, validation, clôture | `PayCheck`, `PayAnomaly` | Contrôles (net < 0, < SMIG, quotité, écart > x %, CNPS manquant), validation par un autre que le calculateur, clôture : numérotation sans trou, empreinte, verrou (T6) |
| SD08 | Rappels et régularisations | `Recall` | Recalcul d'une période close avec les règles du moment ou les nouvelles, différence portée en rubriques de rappel |
| SD09 | Solde de tout compte | `Payslip(type=final)` | Déclenché par `hr.exit_confirmed` : prorata, indemnité de congés (soldes de 33), préavis, indemnité de licenciement (formule du pack), certificat |
| SD10 | Déclarations | `Agency`, `Declaration`, `DeclarationLine` | États par organisme et période (DIPE), récapitulatif annuel, figés à la clôture |
| SD11 | Restitution | Livre de paie, journal de paie, bulletins PDF | Exports, masse salariale, coût employeur |
| SD12 | Liens sortants | `AccountingMap`, événements `payroll.closed` | Données pour comptabilité et virements (add-ons) ; pas d'appel direct |

Classes pressenties : **28** (dont 4 de configuration du pack), cohérent avec un module de niveau ERP.

---

## 6. Test de profondeur

- [x] D01–D18 couverts ou exclus avec raison (D03, D06 exclus ; D16 IA exclue).
- [x] Chaque sous-domaine a un référentiel ou paramètre, un cycle de vie, un rapport ou un export.
- [x] Matrice de conformité sans élément sans décision (points ⚠ = valeurs à confirmer, pas des trous).
- [x] Comparaison : aucun manque non justifié (net → brut en Devrait ; prêts, virements, comptabilité, portail en add-ons).
- [x] 28 classes.

---

## 7. Valeurs du pack Cameroun à confirmer (⚠)

Recherche faite le 21/12/2026. Les sources trouvées sont surtout secondaires ; **aucune valeur ne sera livrée sans date d'effet et référence**, et toutes porteront le marqueur VERIFY jusqu'à validation par un juriste ou un expert-comptable.

| Valeur | Retenue provisoirement | Fiabilité | Source |
|--------|------------------------|-----------|--------|
| Plafond CNPS mensuel | 750 000 FCFA | Confirmé (décret 2016, repris pour 2025) | [Ecomatin](https://ecomatin.net/cnps-les-cotisations-sociales-grimpent-a-225-milliards-de-fcfa-malgre-une-baisse-de-16-des-nouvelles-immatriculations), [Camer.be](https://www.camer.be/amp/63115/11:1/contact.html) |
| Pension (PVID) salarié / employeur | 4,2 % / 4,2 % | Probable (part salariale passée de 2,8 à 4,2 % en 2016) | [Camer.be](https://www.camer.be/amp/63115/11:1/contact.html), [CLEISS](https://www.cleiss.fr/docs/cotisations/cameroun.html) |
| Prestations familiales (employeur) | 7 % général ; 5,65 % agricole ; 3,7 % enseignement privé | À confirmer | [CLEISS](https://www.cleiss.fr/docs/cotisations/cameroun.html), [Copeps](https://copeps.fr/actualites/cotisation-cnps-au-cameroun/) |
| Accidents du travail | Selon classe de risque (A, B, C : 1,75 / 2,5 / 5 %) | Principe confirmé, taux à confirmer | [Copeps](https://copeps.fr/actualites/les-cotisations-sociales-au-cameroun/) |
| IRPP : abattement 30 %, déduction 500 000 par an, barème 10 / 15 / 25 / 35 % (tranches 2 M, 3 M, 5 M) | Oui | Probable | [DGI — Tout savoir sur l'IRPP](https://www.impots.cm/sites/default/files/documents/TOUT%20SAVOIR%20SUR%20L'IRPP_0.pdf), [lefisk](https://lefisk.cm/blog/irpp-cameroun-tout-savoir-bareme-salaires-ircm-bnc-igs-pdf), [kamerpower](https://kamerpower.com/fr/bareme-fiscalite-du-cameroun-bareme-impots/amp/) |
| CAC | 10 % de l'IRPP, en sus | **Divergence** (une source l'intègre au barème) | [lefisk simulateur](https://lefisk.cm/outils/sim-salaire), [macalculatriceenligne](https://macalculatriceenligne.com/afrique/calcul-ir-cameroun/) |
| Seuil de non-retenue IRPP | 62 000 FCFA par mois | Probable | [lesafriques](https://lesafriques.com/2026/11/impot-cameroun-2026-ifu-teledeclaration-bareme-irpp/) |
| CFC salarié / employeur ; FNE employeur | 1 % / 1,5 % ; 1 % | À confirmer | [lefisk simulateur](https://lefisk.cm/outils/sim-salaire), [DGI fiche impôts](https://impots.cm/sites/default/files/documents/FT%20imp%C3%B4ts%20et%20taxes%20du%20syst%C3%A8me%20fiscal%20Camerounais%202.pdf) |
| RAV, TDL | Barèmes par tranche de salaire | **Divergence** sur les tranches | idem |
| SMIG | — | **Non trouvé** : décret à fournir | — |
| Loi de finances 2025 / 2026 | Changements éventuels du barème | Non vérifié | [MINFI 2025](https://minfi.gov.cm/wp-content/uploads/2025/01/Expose_Meesures_Fiscales_lancement_du_budget_2025_Fr.pdf) |
| Format de fichier DIPE | — | À obtenir auprès de la DGI / CNPS | — |

Conséquence de conception : comme le moteur est générique et les valeurs datées, une correction du pack n'exige aucune modification de code, seulement une nouvelle version de constante ou de barème.

---

## 8. Décisions (validées le 21/12/2026)

1. Formules : langage déclaratif et sûr, évalué sans `eval` Python.
2. SoD1 : celui qui calcule une campagne ne la valide pas.
3. Calcul net → brut : Devrait, après le MVP.
4. `payroll_cm` livré avec les valeurs du § 7 marquées VERIFY.
