# 34 Recrutement — Étape 1b : référentiel métier, normes et sous-domaines

Statut : **validé** (22/12/2026). Suit `01-cadrage.md`. Les points marqués ⚠ attendent une décision (§ 8).

Rôle dans le groupe 5 : le recrutement se termine par la **conversion** du candidat retenu en salarié du module 31. Le module 31 n'offre pas encore de fonction publique pour créer un salarié et un contrat en brouillon : elle sera ajoutée à `hr.interface` (décision D1).

---

## 1. Normes, lois et référentiels

### 1.1 Liste

| Réf. | Norme / texte | Objet | Usage dans le module |
|------|---------------|-------|----------------------|
| N1 | **ISO 30405:2016** — Management des ressources humaines, lignes directrices sur le recrutement | Processus : besoin, sourcing, sélection, offre, intégration ; expérience candidat ; mesure | Structure du module (SD01 à SD08) |
| N2 | **ISO 30414:2018** — Reporting sur le capital humain | Délai de recrutement (time to fill), coût par recrutement, qualité du recrutement, % de postes pourvus en interne | Rapports R01–R05 |
| N3 | **Convention OIT n° 111** (discrimination dans l'emploi) | Égalité de traitement à l'embauche | Aucun critère d'âge, sexe, religion, origine, situation familiale dans les grilles ; liste de critères interdits contrôlée (RG) |
| N4 | **Code du travail camerounais** (loi n° 92/007 du 14/08/1992) | Contrat de travail, période d'essai, travailleurs étrangers (visa du contrat) | Pris en charge par le module 31 après conversion ; ⚠ articles exacts non vérifiés |
| N5 | **Loi n° 2024/017 du 23/12/2024** relative à la protection des données à caractère personnel au Cameroun | Base légale, information, durée de conservation, droits d'accès et d'effacement | Consentement tracé, durée de conservation P (24 mois), anonymisation, export pour demande d'accès ; ⚠ entrée en vigueur et décrets à confirmer |
| N6 | **ISCO-08 / ESCO** (professions) | Codification des emplois | Réutilise `hr.Job.isco_code` ; pas de nouvelle nomenclature |
| N7 | **schema.org JobPosting** | Publication d'offres lisible par les moteurs de recherche | Add-on `recruitment_careers` ; le MVP prépare les champs (titre, lieu, contrat, date limite, salaire facultatif) |
| N8 | **HR Open Standards** (schémas JSON recrutement) | Échange de candidatures entre logiciels | ⚠ Export JSON des candidatures : Pourrait (hors MVP) |
| N9 | **FNE** (Fonds national de l'emploi) | Service public de placement | Source de candidature « FNE » livrée par défaut ; aucune obligation codée |

### 1.2 Matrice de conformité

| Norme | Élément | Couverture | Champ, fonction ou exclusion |
|-------|---------|------------|------------------------------|
| N1 | Besoin justifié et approuvé | Oui | `Requisition` (motif, budget, approbation) |
| N1 | Description de poste | Oui | `Opening` reprend `hr.Job` + description, compétences (129 si présent) |
| N1 | Sourcing, canaux | Oui | `Source` (liste de valeurs), publication interne ; multidiffusion hors MVP |
| N1 | Sélection structurée | Oui | Pipeline d'étapes, grilles pondérées, jury, entretiens |
| N1 | Information du candidat | Oui | Messages modèles à chaque décision ; 100 % de réponse (RG) |
| N1 | Offre et acceptation | Oui | `JobOffer` (conditions, réponse, date) |
| N1 | Intégration | Partiel | Conversion → module 31 (checklist d'intégration de 31) |
| N1 | Évaluation du processus | Oui | R01–R06 |
| N2 | Time to fill, coût par recrutement, taux interne, taux d'acceptation | Oui | R02–R05 |
| N2 | Qualité du recrutement | Partiel | Fin de période d'essai lue dans 31 (confirmée / rompue) ; R06 |
| N3 | Critères non discriminatoires | Oui | Grilles : critères libres mais liste de termes interdits signalée ; aucun champ sensible sur `Candidate` |
| N5 | Base légale / consentement | Oui | `Consent` (date, texte, origine) |
| N5 | Durée de conservation | Oui | P (24 mois après dernière activité), anonymisation planifiée, vivier = consentement renouvelé |
| N5 | Droit d'accès / effacement | Oui | Export de la fiche candidat ; anonymisation à la demande |
| N6 | Code profession | Oui | Via `hr.Job` |
| N7 | Offre publiable | Partiel | Champs présents ; publication : add-on |
| N8 | Export normalisé | ⚠ | Proposé : hors MVP |

---

## 2. Logiciels de référence

| Fonctionnalité |   Recrutement | Greenhouse | Workday / SAP SuccessFactors | Décision Omni |
|----------------|------------------|------------|------------------------------|---------------|
| Demande de recrutement approuvée | Non | Oui | Oui | **Retenue** |
| Pipeline Kanban configurable par offre | Oui | Oui | Oui | **Retenue** (modèles de pipeline) |
| Fiche candidat unique, dédoublonnage | Partiel | Oui | Oui | **Retenue** |
| Grilles d'évaluation pondérées (scorecards) | Partiel | Oui | Oui | **Retenue** |
| Avis du jury masqués avant sa propre évaluation | Non | Oui | Partiel | **Retenue** (paramètre) |
| Planification d'entretiens, invitation .ics | Oui | Oui | Oui | **Retenue** (sans synchro agenda externe) |
| Proposition d'embauche avec approbation | Partiel | Oui | Oui | **Retenue** (SoD : le demandeur n'approuve pas sa propre offre ⚠ D3) |
| Vivier de talents | Partiel | Oui | Oui | **Retenue** |
| Conversion en salarié | Oui | Intégration | Oui | **Retenue** (via `hr.interface`) |
| Page carrière, candidature en ligne | Oui | Oui | Oui | **Add-on** `recruitment_careers` |
| Extraction du CV par IA | Oui | Partenaires | Oui | **Add-on** `recruitment_cv_parsing` |
| Tests en ligne | Non | Partenaires | Oui | **Add-on** `recruitment_tests` |
| Multidiffusion sur jobboards | Partiel | Oui | Oui | **Écartée** du MVP |

---

## 3. Glossaire métier

| Terme | Définition | Nom technique |
|-------|------------|---------------|
| Demande de recrutement | Besoin d'un poste, motivé et budgété, soumis à approbation | `Requisition` |
| Motif de recrutement | Création, remplacement, renfort, saisonnier… | `RequisitionReason` |
| Offre d'emploi | Annonce ouverte aux candidatures | `Opening` |
| Modèle de pipeline | Suite ordonnée d'étapes réutilisable | `PipelineTemplate`, `PipelineStage` |
| Étape | Position d'une candidature (présélection, entretien RH, entretien manager, test, offre…) | `PipelineStage` (copiée sur l'offre : `OpeningStage`) |
| Source | Canal d'arrivée (cooptation, site, FNE, réseau social, candidature spontanée…) | `Source` |
| Candidat | Personne, fiche unique | `Candidate` |
| Pièce du candidat | CV, lettre, diplôme | `CandidateDocument` |
| Consentement | Base légale tracée | `Consent` |
| Candidature | Candidat × offre | `Application` |
| Mouvement d'étape | Passage d'une étape à une autre, daté, par qui | `StageMove` |
| Motif de refus | Raison normalisée de clôture | `RejectionReason` |
| Entretien | Rendez-vous planifié avec un jury | `Interview`, `InterviewPanelist` |
| Grille d'évaluation | Critères pondérés | `Scorecard`, `ScorecardCriterion` |
| Évaluation | Notes d'un évaluateur pour une candidature | `Evaluation`, `EvaluationScore` |
| Proposition d'embauche | Conditions proposées, approbation, réponse | `JobOffer` |
| Vivier | Ensemble de candidats à recontacter | `TalentPool`, `PoolMember` |
| Modèle de message | Texte de réponse au candidat | `MessageTemplate` |
| Message envoyé | Trace de communication | `CandidateMessage` |

---

## 4. Liste de profondeur

| # | Dimension | Couverture |
|---|-----------|------------|
| D01 | Référentiels | Motifs, sources, motifs de refus, modèles de pipeline, grilles, modèles de messages |
| D02 | Types configurables | Modèle de pipeline (étapes, étape « offre », étape « embauché »), grille par offre |
| D03 | Métadonnées | **Exclue** (Omni Studio) |
| D04 | Entrée | Saisie, import CSV de candidatures, cooptation par un salarié, (add-on : formulaire public) |
| D05 | Vie | Pipeline, entretiens, évaluations, décision, proposition |
| D06 | Physique | **Exclue** (lieu d'entretien en texte) |
| D07 | Numérique | CV et pièces en stockage protégé, aperçu, téléchargement tracé |
| D08 | Mouvements | Mouvements d'étape tracés (T4) ; transfert d'un candidat vers une autre offre |
| D09 | Masse | Déplacement et refus groupés avec message ; ajout au vivier en masse |
| D10 | Sortie | Embauche (conversion), refus motivé, désistement, offre pourvue / annulée, anonymisation |
| D11 | Conformité | Consentement, conservation, non-discrimination, réponse à chaque candidat, droits d'accès |
| D12 | Organisation | Cloisonnement par entité ; manager demandeur et jury limités à leurs offres |
| D13 | Collaboration | Jury, commentaires internes, mentions ; notes masquées avant sa propre évaluation |
| D14 | Interopérabilité | Export CSV, iCalendar des entretiens ; JSON HR Open (⚠ hors MVP) |
| D15 | Publication | Publication interne (salariés) au MVP ; publique : add-on |
| D16 | Recherche et IA | Recherche plein texte nom / email / téléphone / mots-clés ; IA : add-on |
| D17 | Pilotage | Entonnoir, délais, sources, acceptation, coûts, diversité des sources, qualité (période d'essai) |
| D18 | Exploitation | Valeurs par défaut idempotentes ; tâche quotidienne (anonymisation, relances, offres échues) |

---

## 5. Carte des sous-domaines

| SD | Sous-domaine | Objets | Fonctions et règles clés |
|----|--------------|--------|--------------------------|
| SD01 | Demandes de recrutement | Requisition, RequisitionReason | Circuit manager → RH → direction (si budget hors plan) ; nombre de postes, emploi `hr.Job`, unité, contrat, salaire indicatif ; une demande approuvée ouvre une offre |
| SD02 | Offres | Opening, OpeningStage | Statuts brouillon → publiée → suspendue → pourvue / annulée ; date limite ; publication interne ; pipeline copié du modèle |
| SD03 | Candidats | Candidate, CandidateDocument, Consent | Fiche unique, dédoublonnage email / téléphone, salarié interne lié, consentement, anonymisation |
| SD04 | Candidatures et pipeline | Application, StageMove, Source, RejectionReason | Kanban, mouvement tracé, refus motivé + message, désistement, transfert vers une autre offre |
| SD05 | Entretiens | Interview, InterviewPanelist | Planification, jury, invitation .ics, compte-rendu ; conflit d'horaire signalé |
| SD06 | Évaluation | Scorecard, ScorecardCriterion, Evaluation, EvaluationScore | Grille pondérée par offre, note globale calculée, notes masquées (P), recommandation |
| SD07 | Proposition et embauche | JobOffer | Conditions, approbation, réponse du candidat ; conversion en salarié + contrat brouillon dans 31 ; offre pourvue quand le nombre de postes est atteint |
| SD08 | Vivier et communication | TalentPool, PoolMember, MessageTemplate, CandidateMessage | Vivier avec consentement, messages modèles, historique des échanges |
| SD09 | Pilotage | (lectures) | R01–R06 |

Liens : 31 (emplois, unités, conversion, période d'essai pour R06), 129 (compétences requises de l'emploi affichées, facultatif), 10 Calendrier (facultatif), 5 Notifications.

---

## 6. Test de profondeur

- [x] D01–D18 couverts ou exclus avec raison (D03, D06 exclus).
- [x] Chaque sous-domaine a un référentiel ou paramètre, un cycle de vie, un rapport ou export.
- [x] Matrice de conformité : chaque élément décidé (⚠ = textes à confirmer ou choix § 8).
- [x] Comparaison : manques justifiés (page carrière, IA, tests → add-ons ; multidiffusion écartée).
- [x] **24 classes** pressenties.

---

## 7. Textes à confirmer (⚠)

| Point | Statut | Effet sur le code |
|-------|--------|-------------------|
| Loi n° 2024/017 sur les données personnelles : entrée en vigueur, durée de conservation des candidatures | À confirmer | Durée en paramètre (24 mois par défaut) ; aucun calcul légal codé |
| Articles du Code du travail sur l'embauche et la période d'essai | Non vérifiés | Aucun (gérés par 31) |
| Ratification de la convention OIT 111 | À confirmer | Aucun (règle interne de non-discrimination) |

Aucune recherche en ligne n'a été faite à cette étape : ces références sont à confirmer par un juriste.

---

## 8. Décisions (validées le 22/12/2026)

| # | Question | Proposition |
|---|----------|-------------|
| D1 | Conversion en salarié | Ajouter à `hr.interface` une fonction `hire_candidate(...)` qui crée le salarié et un **contrat en brouillon** ; le gestionnaire RH le complète et l'active dans 31 (cadrage, décision 2). Petite modification du module 31. |
| D2 | Avis du jury | Masqués tant que l'évaluateur n'a pas rendu le sien (paramètre, activé par défaut) ; le chargé de recrutement voit tout. |
| D3 | Approbation de la proposition d'embauche | Obligatoire au-delà du salaire indicatif de la demande ; l'approbateur ne peut pas être le chargé qui a rédigé la proposition (séparation des tâches). |
| D4 | Conservation des candidats non retenus | 24 mois après la dernière activité, puis anonymisation automatique ; le vivier exige un consentement renouvelé. |
| D5 | Candidature interne | Un salarié peut postuler aux offres publiées en interne ; son manager est informé à l'étape « entretien » (paramètre), pas à la candidature. |
