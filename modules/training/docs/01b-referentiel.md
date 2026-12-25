# 129 Formation et compétences — Étape 1b : référentiel métier, normes et sous-domaines

Statut : **validé** (21/12/2026). Suit `01-cadrage.md`. Les points marqués ⚠ attendent une décision (§ 8).

Rôle dans le groupe 5 : le module 78 Planning d'équipes appelle déjà `training.interface.has_qualification(employee_id, code, on)` pour sa règle RG11 (qualification requise sur un poste de travail). Le module 128 SST lira les mêmes habilitations. Cette interface est donc un **livrable obligatoire** du MVP.

---

## 1. Normes, lois et référentiels

### 1.1 Liste

| Réf. | Norme / texte | Objet | Usage dans le module |
|------|---------------|-------|----------------------|
| N1 | **ISO 10015:2019** — Management de la qualité, lignes directrices pour le management des compétences et le développement des personnes | Cycle : analyser les besoins → concevoir et planifier → réaliser → évaluer les résultats | Structure du module (SD03 à SD07) |
| N2 | **ISO 9001:2015 § 7.2** — Compétences | Déterminer les compétences nécessaires, s'assurer qu'elles sont acquises, évaluer l'efficacité des actions, **conserver des preuves** | Profils par emploi, évaluation, preuves conservées |
| N3 | **ISO 30414:2018** — Reporting sur le capital humain | Indicateurs : coût de formation, heures par salarié, % de salariés formés, taux de couverture des compétences | Rapports R01–R06 |
| N4 | **ISO 29993:2017** — Services de formation hors éducation formelle | Information des apprenants, objectifs, évaluation, retours | Fiche de formation, évaluation à chaud |
| N5 | **Modèle de Kirkpatrick** (4 niveaux : réaction, apprentissage, comportement, résultats) | Évaluation de l'efficacité | Évaluation à chaud (niveau 1), acquis (2), à froid par le manager (3) ; niveau 4 hors MVP |
| N6 | **ESCO** (classification européenne des aptitudes, compétences, certifications et professions) | Taxonomie de compétences avec URI stables | Champ `external_uri` sur compétence ; import CSV ESCO facultatif (D14) |
| N7 | **Open Badges 3.0 / W3C Verifiable Credentials** | Attestations vérifiables | ⚠ Export JSON d'une attestation : Pourrait (hors MVP) |
| N8 | **SCORM 1.2 / 2004, xAPI, cmi5** | Contenus e-learning | Exclus : add-on `training_elearning` |
| N9 | **Code du travail camerounais** (loi n° 92/007 du 14/08/1992) | Formation et apprentissage, obligations de l'employeur | ⚠ Articles exacts à confirmer ; aucun calcul légal dépendant |
| N10 | **Loi n° 2018/010 du 11/07/2018** régissant la formation professionnelle au Cameroun | Cadre de la formation professionnelle, organismes agréés | ⚠ À confirmer ; champ « organisme agréé » + n° d'agrément |
| N11 | **FNE** (Fonds national de l'emploi) | Contribution 1 % prélevée par la paie (module 32), financement de formations | Déclarations au fonds : add-on `training_fund` |
| N12 | Habilitations réglementaires (électrique, travail en hauteur, conduite d'engins, secourisme, HACCP…) | Validité limitée, recyclage obligatoire | Type configurable « habilitation » avec durée de validité et recyclage (SD06) ; aucune liste nationale codée en dur |

### 1.2 Matrice de conformité

| Norme | Élément | Couverture | Champ, fonction ou exclusion |
|-------|---------|------------|------------------------------|
| N1 / N2 | Compétences requises par fonction | Oui | `JobSkillRequirement` (emploi hr.Job × compétence × niveau requis, critique) |
| N1 / N2 | Compétences détenues | Oui | `EmployeeSkill` (niveau, date, source, évaluateur) + `SkillAssessment` historique |
| N1 | Analyse des besoins | Oui | `TrainingNeed` (origine : écart, manager, salarié, réglementaire, projet) |
| N1 | Plan et budget | Oui | `TrainingPlan` annuel, `PlanLine`, budget prévu / engagé / réalisé |
| N1 | Conception | Partiel | `Course` (objectifs, programme, prérequis, modalités, durée) ; conception pédagogique détaillée hors périmètre |
| N1 / N4 | Réalisation | Oui | `Session`, `Enrollment`, `SessionSlot`, `Attendance` (émargement) |
| N1 / N5 | Évaluation à chaud (niveau 1) | Oui | `Evaluation` kind=reaction, questionnaire configurable |
| N5 | Acquis (niveau 2) | Oui | Résultat et note de l'inscription (réussi / échoué) |
| N5 | Transfert (niveau 3) | Oui | `Evaluation` kind=follow_up par le manager à J+P (paramètre), met à jour les compétences |
| N5 | Résultats (niveau 4) | Non | Hors MVP : indicateurs business non disponibles |
| N2 | Preuves conservées | Oui | `Certificate` (attestation PDF, empreinte), feuilles d'émargement, rétention paramétrée |
| N3 | Coût de formation, heures par salarié, % formés, couverture des compétences | Oui | R01–R06 |
| N4 | Information préalable de l'apprenant | Oui | Convocation N02 (objectifs, lieu, horaires, prérequis) |
| N6 | Identifiant externe de compétence | Oui | `Skill.external_uri` ; import CSV |
| N7 | Attestation vérifiable | ⚠ | Proposé : Pourrait (D3) |
| N8 | E-learning | Non | Add-on `training_elearning` |
| N10 | Organisme agréé | Oui | `Provider.accreditation_number`, `accreditation_until` |
| N11 | Financement / déclarations | Partiel | `Session.funding` (fonds, montant pris en charge) ; déclarations : add-on `training_fund` |
| N12 | Validité, recyclage, alerte | Oui | `QualificationType.validity_months`, `Qualification.expires_on`, alertes N05 (J-P), interface `has_qualification` |

---

## 2. Logiciels de référence

| Fonctionnalité |   (Compétences + eLearning) | SAP SuccessFactors Learning | Cornerstone / Talentsoft | Décision Omni |
|----------------|-------------------------------|-----------------------------|--------------------------|---------------|
| Référentiel de compétences à niveaux | Oui (types, niveaux) | Oui | Oui | **Retenue** |
| Profils requis par emploi + écarts | Partiel | Oui | Oui | **Retenue** (matrice d'écarts, R03) |
| Catalogue, sessions, inscriptions, liste d'attente | Partiel (événements) | Oui | Oui | **Retenue** |
| Circuit de demande (salarié → manager → RF) | Non | Oui | Oui | **Retenue** (paramétrable) |
| Plan annuel et budget | Non | Partiel | Oui | **Retenue** |
| Émargement par demi-journée | Non | Oui | Oui | **Retenue** |
| Évaluations à chaud et à froid | Sondage | Oui | Oui | **Retenue** |
| Certifications avec expiration et recyclage auto | Non | Oui | Oui | **Retenue** (+ besoin de recyclage créé automatiquement) |
| Matrice de polyvalence | Non | Non | Partiel | **Retenue** (utile à 78 et à l'industrie) |
| Plan de développement individuel | Non | Oui | Oui | **Retenue** (simple : objectifs + actions) |
| E-learning SCORM | Oui | Oui | Oui | **Add-on** `training_elearning` |
| Entretiens annuels | Oui (appraisal) | Module à part | Oui | **Add-on** `training_reviews` |
| Recommandations par IA | Non | Oui | Oui | **Écartée** du MVP (D16) |

---

## 3. Glossaire métier

| Terme | Définition | Nom technique |
|-------|------------|---------------|
| Famille de compétences | Regroupement (technique, managériale, sécurité, langue…) | `SkillFamily` |
| Compétence | Savoir, savoir-faire ou savoir-être évaluable | `Skill` |
| Échelle de niveaux | Niveaux ordonnés d'une compétence (ex. 1 Notions → 4 Expert) | `SkillScale`, `SkillLevel` |
| Profil de compétences | Compétences et niveaux requis pour un emploi | `JobSkillRequirement` (vers `hr.Job`) |
| Compétence détenue | Niveau actuel d'un salarié | `EmployeeSkill` |
| Évaluation de compétence | Constat daté d'un niveau, avec source | `SkillAssessment` |
| Type d'habilitation | Qualification réglementaire avec durée de validité | `QualificationType` |
| Habilitation | Qualification détenue, datée, avec échéance | `Qualification` |
| Organisme de formation | Prestataire externe | `Provider` |
| Formateur | Interne (employé) ou externe | `Trainer` |
| Formation | Entrée du catalogue | `Course` |
| Catégorie de formation | Classement du catalogue | `CourseCategory` |
| Besoin de formation | Demande ou écart à traiter | `TrainingNeed` |
| Plan de formation | Programme annuel budgété | `TrainingPlan`, `PlanLine` |
| Session | Réalisation datée d'une formation | `Session` |
| Créneau | Demi-journée ou plage d'une session | `SessionSlot` |
| Inscription | Participation d'un salarié à une session | `Enrollment` |
| Émargement | Présence par créneau | `SlotAttendance` |
| Questionnaire d'évaluation | Modèle de questions | `EvaluationForm`, `EvaluationQuestion` |
| Évaluation | Réponses à chaud ou à froid | `Evaluation` |
| Attestation | Preuve de réalisation | `Certificate` |
| Plan de développement individuel | Objectifs et actions d'un salarié | `DevelopmentPlan`, `DevelopmentAction` |
| Frais de session | Coûts (pédagogie, déplacement, salle) | `SessionCost` |
| Financement | Prise en charge par un fonds | champs de `Session` / `SessionCost` |

---

## 4. Liste de profondeur

| # | Dimension | Couverture |
|---|-----------|------------|
| D01 | Référentiels | SD01 (familles, compétences, échelles), SD02 (profils), SD06 (types d'habilitation), SD04 (catégories, organismes) |
| D02 | Types configurables | `QualificationType` (validité, recyclage, bloquant), `CourseCategory`, modalités (présentiel, distanciel, mixte, en poste) |
| D03 | Métadonnées | **Exclue** : champs suffisants ; extension par Omni Studio (81) |
| D04 | Entrée | Besoins (saisie, demande du salarié, écarts calculés, recyclage automatique), import CSV de compétences et d'historique de formations |
| D05 | Vie | Circuit besoin → plan → session → inscription → réalisation → évaluation ; réévaluation des compétences |
| D06 | Physique | Partiel : salle et lieu de session (texte, ou ressource si un module de réservation est présent) ; pas d'inventaire |
| D07 | Numérique | Supports de cours, attestations PDF, feuilles d'émargement signées (pièces jointes, stockage protégé) |
| D08 | Mouvements | Inscriptions, liste d'attente, désistement, remplacement (T4 : qui, quand) |
| D09 | Masse | Inscription groupée (par unité, par emploi, par écart), émargement groupé, génération groupée d'attestations |
| D10 | Sortie | Clôture de session, clôture du plan annuel, archivage des formations, habilitations expirées ; sortie du salarié → inscriptions futures annulées |
| D11 | Conformité | Habilitations obligatoires par emploi, alertes d'échéance, preuves conservées (durée paramétrée), données personnelles (évaluations visibles du salarié, manager, RF) |
| D12 | Organisation | Cloisonnement par entité ; périmètre manager via `hr.can_on_employee` ; sessions inter-entités possibles (⚠ D4) |
| D13 | Collaboration | Circuit de validation des demandes, commentaires, tâches (12) en option |
| D14 | Interopérabilité | Exports CSV / iCalendar des sessions ; import CSV compétences (compatible ESCO) ; export attestation |
| D15 | Publication | Catalogue visible des salariés (portail interne) ; pas de portail public |
| D16 | IA | **Exclue** du MVP (suggestion de formations par écart = règle simple, pas d'IA) |
| D17 | Pilotage | R01–R08 : réalisé / plan, coût, heures, couverture, habilitations à échéance, polyvalence, satisfaction |
| D18 | Exploitation | `defaults.py` idempotent (familles, échelle 4 niveaux, catégories, types d'habilitation courants, questionnaire à chaud), tâche quotidienne (échéances, relances d'évaluation) |

---

## 5. Carte des sous-domaines

| SD | Sous-domaine | Objets | Fonctions et règles clés |
|----|--------------|--------|--------------------------|
| SD01 | Référentiel de compétences | SkillFamily, Skill, SkillScale, SkillLevel | Échelles par famille ; compétence archivée jamais supprimée si utilisée ; import CSV / ESCO |
| SD02 | Profils et écarts | JobSkillRequirement | Niveau requis, compétence critique ; calcul des écarts salarié × emploi ; matrice de polyvalence par unité |
| SD03 | Compétences des salariés | EmployeeSkill, SkillAssessment | Historique daté ; sources : évaluation manager, formation réussie, auto-évaluation (validée), import ; **mise à jour par formation = proposition validée par le manager** (décision 1 du cadrage) |
| SD04 | Catalogue | CourseCategory, Course, Provider, Trainer, EvaluationForm | Formation interne / externe, modalité, durée, coût unitaire, compétences visées et niveau atteint, habilitation délivrée, prérequis |
| SD05 | Besoins et plan | TrainingNeed, TrainingPlan, PlanLine | Besoins de 5 origines ; arbitrage ; plan annuel budgété ; suivi prévu / engagé / réalisé ; clôture du plan |
| SD06 | Habilitations | QualificationType, Qualification | Validité en mois, préavis de recyclage, besoin de recyclage créé automatiquement, interface `has_qualification` pour 78 et 128, événement `training.qualification_expired` |
| SD07 | Sessions et inscriptions | Session, SessionSlot, Enrollment, SlotAttendance, SessionCost | Capacité, liste d'attente, convocation, émargement par créneau, taux de présence minimal pour réussir, coûts réels, annulation |
| SD08 | Évaluation et preuves | EvaluationQuestion, Evaluation, Certificate | À chaud (participant), à froid (manager, J+P), attestation PDF numérotée avec empreinte |
| SD09 | Développement individuel | DevelopmentPlan, DevelopmentAction | Objectifs datés, actions (formation, tutorat, mission), suivi ; visible du salarié |
| SD10 | Pilotage | (lectures) | R01–R08, exports CSV |

Liens : hr (salariés, emplois, unités, managers, sortie), 78 (qualifications des postes), 128 (habilitations SST), 32 (aucun lien direct au MVP ; coût salarial hors champ), 10 Calendrier (événements de session, facultatif).

---

## 6. Test de profondeur

- [x] D01–D18 couverts ou exclus avec raison (D03, D16 exclus ; D06 partiel).
- [x] Chaque sous-domaine a un référentiel ou paramètre, un cycle de vie, un rapport ou export.
- [x] Matrice de conformité : chaque élément décidé (⚠ = textes à confirmer ou choix § 8).
- [x] Comparaison : manques justifiés (e-learning, entretiens → add-ons ; IA écartée).
- [x] **27 classes** pressenties.

---

## 7. Textes à confirmer (⚠)

| Point | Statut | Effet sur le code |
|-------|--------|-------------------|
| Articles du Code du travail sur la formation | Non vérifié | Aucun (documentation seulement) |
| Loi 2018/010 sur la formation professionnelle, agrément des organismes | À confirmer | Champs d'agrément facultatifs |
| Modalités FNE de prise en charge | Hors MVP | Add-on `training_fund` |
| Liste des habilitations obligatoires au Cameroun | Non fournie | Livrées comme **exemples désactivables** (secourisme, électrique, hauteur, engins) sans durée imposée par la loi : durées par défaut marquées VERIFY |

---

## 8. Décisions (validées le 21/12/2026)

| # | Question | Proposition |
|---|----------|-------------|
| D1 | Une session réussie met-elle à jour la compétence directement ? | **Non** : elle crée une proposition que le manager valide (cadrage, décision 1). Paramètre pour l'automatiser (P). |
| D2 | Une habilitation expirée bloque-t-elle l'affectation dans 78 ? | Interface `has_qualification` livrée ; 78 la traite déjà en avertissement. ⚠ Passer RG11 de 78 en **bloquant si le type d'habilitation est marqué « bloquant »** (petite modification de 78). |
| D3 | Attestation vérifiable Open Badges | **Pourrait**, hors MVP ; attestation PDF avec empreinte au MVP. |
| D4 | Sessions partagées entre entités | **Non** au MVP : une session appartient à une entité ; inscription d'un salarié d'une autre entité refusée. |
| D5 | Circuit de demande de formation | Salarié → manager → responsable formation, la validation manager étant désactivable par paramètre. |
