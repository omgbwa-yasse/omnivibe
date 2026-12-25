# 31 Dossiers RH — Étape 1b : référentiel métier, normes et sous-domaines

Statut : **proposé** (21/12/2026). Précédent : `01-cadrage.md`. Suivant : `02-fonctionnalites.md`.

Convention : ⚠ = référence à vérifier sur le texte officiel avant l'étape 3 (numéro d'article, seuil ou délai). Aucune valeur légale n'est écrite dans le code : tout passe par le pack pays (`pack_cm`, `payroll_cm`) et les paramètres.

---

## 1. Normes, lois et référentiels

### 1.1 Liste

| Code | Référence | Portée | Usage dans le module |
|------|-----------|--------|----------------------|
| N1 | **Code du travail du Cameroun** — loi n° 92/007 du 14 août 1992 et ses décrets d'application | Pays (pack `cm`) | Types de contrats, CDD, essai, suspension, rupture, préavis, certificat de travail, registre de l'employeur |
| N2 | Conventions collectives nationales (par branche) | Pays, branche | Catégories, échelons, salaires minimaux, ancienneté, préavis conventionnels |
| N3 | Réglementation CNPS (immatriculation de l'employeur et des travailleurs, déclarations) | Pays | N° d'immatriculation, déclaration d'embauche ⚠ délai |
| N4 | Déclaration statistique des mouvements de main-d'œuvre (DSMO), annuelle | Pays | Export des entrées, sorties, effectifs par catégorie ⚠ format |
| N5 | Loi camerounaise sur la protection des données à caractère personnel (2024) ⚠ référence exacte | Pays | Base légale, finalités, durée de conservation, droits des personnes |
| N6 | OIT C158 (licenciement), C111 (discrimination), C183 (maternité), C095 (protection du salaire) | International | Motif de rupture obligatoire, champs interdits, suspension pour maternité |
| N7 | **CITP-08 / ISCO-08** (classification internationale des professions, OIT) | International | Code de profession de chaque emploi (statistiques, DSMO) |
| N8 | **ISO 30414:2018** — rapport sur le capital humain | International | Indicateurs de pilotage (effectif, rotation, ancienneté, diversité, postes vacants) |
| N9 | **HR Open Standards** (ex-HR-XML), JSON | International | Format d'échange des fiches employé et des contrats (import/export) |
| N10 | ISO 3166 (pays), ISO 639 (langues), ISO 4217 (devises), ISO 8601 (dates), ISO 5218 (sexe), E.164 (téléphones), ISO 13616 (IBAN) | International | Typage et validation des champs |
| N11 | OHADA / SYSCOHADA (effectif et masse salariale dans les états financiers) | Régional | Indicateurs exportés, pas d'écriture dans ce module |

### 1.2 Matrice de conformité

| Norme | Élément | Couverture | Champ, fonction ou exclusion justifiée |
|-------|---------|------------|----------------------------------------|
| N1 | Types de contrat (CDI, CDD, travail temporaire, apprentissage, stage) | Oui | `ContractType` (T1), livré par le pack |
| N1 | CDD : durée maximale et nombre de renouvellements ⚠ | Oui | `ContractType.max_duration_months`, `max_renewals` ; RG contrôle à la création d'un avenant de prolongation ; requalification signalée |
| N1 | Période d'essai : durée max par catégorie, renouvelable une fois ⚠ | Oui | `ProbationRule` (type de contrat × catégorie → durée max, renouvellements) ; `Contract.probation_end` |
| N1 | Contrat écrit et mentions obligatoires | Oui | Modèle de contrat (module 121) avec variables ; liste des mentions par type |
| N1 | Visa du contrat par l'administration du travail pour certains contrats (ex. travailleurs étrangers) ⚠ | Oui | `ContractType.requires_visa`, `Contract.visa_date`, `visa_reference` ; pièce exigée |
| N1 | Suspension du contrat (maladie, maternité, service, mise à pied…) | Oui | `ContractSuspension` (motif, dates) ; état `suspended` de l'emploi |
| N1 | Rupture : démission, licenciement (motif légitime), fin de CDD, retraite, décès, rupture d'essai, accord | Oui | `ExitReason` (liste du pack) avec indicateurs `requires_notice`, `requires_motive`, `severance_eligible` |
| N1 | Préavis selon catégorie et ancienneté ⚠ | Oui | `NoticeRule` (catégorie × tranche d'ancienneté → durée) livré par le pack ; calcul proposé, modifiable avec motif |
| N1 | Certificat de travail à la sortie (dates, emplois) | Oui | Modèle PDF `hr_work_certificate` généré à l'état « sorti » |
| N1 | Registre de l'employeur (tenu à jour, contrôlable) ⚠ forme | Oui | Rapport R01 registre du personnel, export PDF horodaté et figé |
| N1 | Déclaration d'établissement / d'ouverture | Non | Hors périmètre : formalité de l'entreprise, pas du dossier employé |
| N2 | Catégorie, échelon, salaire minimum conventionnel | Oui | `CollectiveAgreement`, `PayGrade` (catégorie × échelon → minimum, date d'effet) ; contrôle salaire ≥ minimum (avertissement ou blocage paramétrable) |
| N2 | Avancement automatique d'échelon à l'ancienneté | Oui | `PayGrade.next_step_after_months` ; tâche planifiée qui **propose** l'avancement (mouvement à valider) |
| N3 | N° d'immatriculation CNPS du travailleur | Oui | `Employee.social_security_number` (sensible), format validé par le pack |
| N3 | Déclaration d'embauche ⚠ délai | Oui | Alerte et checklist d'entrée ; dépôt effectif hors module (formalité), date et référence saisies |
| N4 | DSMO : effectif au 1er janvier et au 31 décembre, entrées, sorties par catégorie, sexe, nationalité ⚠ | Oui | R07 + export au format défini par le pack |
| N5 | Finalité et base légale du traitement | Oui | Documentée dans `docs/conformite.md` ; déclarée au registre des traitements (module 125) si installé |
| N5 | Minimisation, accès restreint aux données sensibles | Oui | Champs sensibles, droit `hr.view_sensitive`, journal d'accès aux fiches |
| N5 | Durée de conservation après départ | Oui | P (durée par catégorie de données) + anonymisation planifiée ; conservation légale du registre prioritaire |
| N5 | Droit d'accès et de rectification de l'employé | Oui | Export du dossier ; demandes de modification (`hr_portal`) |
| N6 | Pas de champ discriminant inutile | Oui | Religion, ethnie, opinion, appartenance syndicale : **exclus** du modèle. Sexe et nationalité conservés (obligations légales et statistiques) |
| N6 | Protection de la maternité | Oui | Suspension motif « maternité », alerte de rupture interdite pendant la suspension (RG) |
| N7 | Code de profession | Oui | `Job.isco_code` (liste CITP-08 livrée en données de référence, 4 chiffres) |
| N8 | Effectif, ETP, entrées, sorties, rotation, ancienneté moyenne, pyramide des âges, répartition par sexe, postes vacants, délai de remplacement | Oui (sauf indicateurs d'autres modules) | R02–R06. Coûts de main-d'œuvre → 32 ; formation → 129 ; santé et sécurité → 128 ; recrutement → 34 |
| N9 | Person, Employment, Position, Organization | Partiel | Export/import JSON des personnes, contrats et emplois ; les autres objets HR Open Standards relèvent de 34 et 129 |
| N10 | Codes pays, langue, devise, dates, sexe, téléphone, IBAN | Oui | Champs typés, validateurs du noyau |
| N11 | Effectif moyen et masse salariale pour les notes annexes | Non ici | Effectif moyen : R02 ; masse salariale : 32 Paie |

---

## 2. Logiciels de référence

| Fonction |   (Employés, Contrats) | Sage Paie & RH | OrangeHRM | ChurchWave (membres, ménages) | Décision Omni |
|----------|---------------------------|----------------|-----------|-------------------------------|---------------|
| Fiche employé et vue privée | Oui | Oui | Oui | Membre, ménage | **Retenue**, avec champs sensibles masqués par droit (meilleur que l'onglet « privé » d' ) |
| Contrats et historique | Oui, un contrat actif | Oui, avenants | Basique | — | **Améliorée** : avenants typés, versions de conditions datées |
| Grilles conventionnelles | Non (localisations) | Oui | Non | — | **Retenue**, livrée par pack |
| Mouvements de carrière | Partiel (historique de contrat) | Oui | Partiel | — | **Améliorée** : mouvement tracé (T4) avec validation et date d'effet |
| Checklists d'entrée et de sortie | Oui (plans d'activités) | Partiel | Oui | — | **Retenue**, liées à 12 Tâches si installé, sinon checklist interne |
| Pièces exigées et expirations | Partiel | Oui | Oui | Documents du membre | **Améliorée** : pièces exigées par type de contrat et nationalité, alertes |
| Famille et ayants droit | Nombre d'enfants | Oui (paie) | Oui | Ménage | **Retenue** (sert à la paie et à la santé) |
| Registre du personnel | Non | Oui | Non | — | **Retenue** (obligation N1) |
| Organigramme | Oui | Non | Oui | — | Add-on `hr_org_chart` |
| Libre-service | Oui | Portail payant | Oui | Espace membre | Add-on `hr_portal` |
| Disciplinaire | Non | Partiel | Non | — | Add-on `hr_disciplinary` |
| Champs personnalisés | Studio | Zones libres | Oui | Oui | **Retenue** : profils de métadonnées par type d'employé (T2) + Omni Studio |
| Valeurs par défaut, garde-fous, cloisonnement | — | — | — | Oui | **Retenue** (patrons T6, T10, T11) |

Aucun manque non justifié.

---

## 3. Glossaire métier

| Terme | Définition | Nom technique |
|-------|------------|---------------|
| Employé | Personne liée à l'organisation par un contrat de travail (ou assimilé), passé ou présent | `Employee` |
| Matricule | Identifiant interne unique et stable de l'employé dans l'organisation | `Employee.number` |
| Type d'employé | Catégorie de gestion : salarié, stagiaire, apprenti, consultant, journalier… ; porte les pièces et métadonnées exigées | `EmployeeType` |
| Emploi | Métier générique (« comptable »), avec code CITP-08 | `Job` |
| Poste | Place dans l'organigramme (« comptable fournisseurs, unité Finance ») | `org.Position` (noyau) |
| Affectation | Rattachement daté d'un employé à un poste, une unité et un lieu | `Assignment` |
| Convention collective | Accord de branche fixant catégories et minima | `CollectiveAgreement` |
| Catégorie / échelon | Niveau de classification conventionnelle | `PayGrade` (`category`, `step`) |
| Contrat | Accord de travail : type, dates, conditions | `Contract` |
| Type de contrat | CDI, CDD, apprentissage, stage… et ses règles | `ContractType` |
| Avenant | Modification datée d'un contrat (salaire, poste, durée, temps de travail) | `ContractAmendment` |
| Période d'essai | Période initiale pendant laquelle la rupture est simplifiée | `Contract.probation_end`, `ProbationRule` |
| Suspension | Interruption temporaire du contrat sans rupture | `ContractSuspension` |
| Mouvement | Événement de carrière : embauche, mutation, promotion, changement de poste ou d'échelon, détachement, sortie | `CareerMovement` |
| Motif de sortie | Raison de la fin de la relation de travail | `ExitReason` |
| Préavis | Délai entre la notification de la rupture et la fin du contrat | `NoticeRule`, `Exit.notice_end` |
| Solde de tout compte | Somme due à la sortie, calculée par la paie | événement `hr.exit_confirmed` → 32 |
| Certificat de travail | Attestation des dates et emplois remise à la sortie | modèle `hr_work_certificate` |
| Ayant droit | Conjoint ou enfant à charge déclaré | `Dependent` |
| Personne à prévenir | Contact en cas d'urgence | `EmergencyContact` |
| Pièce du dossier | Document (CNI, diplôme, casier, RIB…) avec date d'expiration | `EmployeeDocument` |
| Pièce exigée | Règle : telle pièce est exigée pour tel type d'employé, de contrat ou nationalité | `DocumentRequirement` |
| Liste de contrôle d'entrée / de sortie | Étapes à accomplir à l'embauche / au départ | `ChecklistTemplate`, `ChecklistRun` |
| Registre du personnel | Liste légale chronologique des employés et de leurs mouvements | rapport R01 |
| Intérim (fonction) | Exercice temporaire d'un poste par un autre employé | `Assignment.kind = acting` |
| Détachement | Mise à disposition d'une autre entité ou organisation, contrat maintenu | `CareerMovement.kind = secondment` |

---

## 4. Liste de profondeur

| # | Dimension | Couverture |
|---|-----------|------------|
| D01 | Référentiels | SD01 (emplois, CITP-08), SD02 (conventions, grilles, règles d'essai et de préavis), listes de valeurs (motifs, niveaux d'études, liens de parenté, types de pièces) |
| D02 | Types configurables | `EmployeeType`, `ContractType`, `DocumentType`, `MovementType` (T1) |
| D03 | Métadonnées | SD10 : profils de métadonnées par type d'employé (T2), par exemple n° de permis pour chauffeurs |
| D04 | Entrée | SD06 : embauche directe, conversion depuis 34 Recrutement, import Excel, réembauche |
| D05 | Vie | SD05 avenants, SD07 mouvements, SD04 famille, SD09 pièces, validation des mouvements sensibles |
| D06 | Physique | **Exclue** : le dossier papier est hors module ; son emplacement relève de 14 Archivage via `hr_documents`. Matériel remis : ligne de checklist (pas de stock) |
| D07 | Numérique | SD09 : pièces en fichiers protégés (T12) ; stockage dans 14 via add-on |
| D08 | Mouvements | SD07 : mouvements de carrière tracés (T4), détachements, intérims |
| D09 | Opérations de masse | Sélection d'employés : augmentation générale par grille, changement d'unité, impression de documents, export ; **pas de chariot** (T5) : les actions groupées sur liste suffisent pour un seul type d'objet |
| D10 | Sortie | SD08 : sortie, préavis, checklist, certificat, archivage du dossier |
| D11 | Conformité | SD11 registre et déclarations, SD13 données personnelles, contrôles légaux (CDD, essai, minimum conventionnel) |
| D12 | Organisation | Cloisonnement par entité, mutation inter-entités, intérims, délégation de la gestion d'une unité à un gestionnaire RH (SD12) |
| D13 | Collaboration | Commentaires, checklists liées aux tâches (12), validation des mouvements (16 Workflows si installé) |
| D14 | Interopérabilité | SD14 : HR Open Standards JSON, CSV/Excel, DSMO, API, événements vers 32/33/34/78/128/129 |
| D15 | Publication | Libre-service employé (add-on `hr_portal`) ; annuaire interne (nom, poste, unité, téléphone pro) dans le module |
| D16 | Recherche et IA | Recherche globale (122) sur nom, matricule, poste ; pas d'IA dans le MVP (champs trop sensibles) |
| D17 | Pilotage | SD15 : indicateurs ISO 30414, tableau de bord RH, alertes d'échéances |
| D18 | Exploitation | SD16 : `defaults.py` (types, listes, CITP-08, pack), commandes, purge et anonymisation planifiées |

---

## 5. Carte des sous-domaines

| SD | Sous-domaine | Objets (classes pressenties) | Fonctions et règles clés | Référentiels / paramètres | Liens |
|----|--------------|------------------------------|--------------------------|---------------------------|-------|
| SD01 | Emplois et structure | `Job`, `JobFamily`, `IscoOccupation` ; lien `org.Position`, `org.Unit` | Catalogue d'emplois (code, famille, CITP-08, catégorie conventionnelle par défaut) ; postes du noyau rattachés à un emploi ; effectif théorique par poste et postes vacants | CITP-08 livré ; familles | Noyau (1) ; 34 (postes à pourvoir) ; 129 (profils de compétences par emploi) |
| SD02 | Conventions et règles légales | `CollectiveAgreement`, `PayGrade`, `ProbationRule`, `NoticeRule` | Grilles datées ; contrôle salaire ≥ minimum ; durée d'essai et préavis calculés ; avancement à l'ancienneté proposé | Livrées par pack ; P : blocage ou avertissement | 32 (salaire de base) |
| SD03 | Dossier employé | `Employee`, `EmployeeType`, `Address` (noyau), `BankAccount`, `Identity` (pièce d'identité principale) | Matricule par gabarit ; dédoublonnage (nom + date de naissance, n° CNPS) ; champs sensibles ; photo ; statut d'emploi calculé à partir des contrats | Types d'employé, niveaux d'études, situation matrimoniale | 9 Contacts (lien facultatif) ; users (compte) |
| SD04 | Famille et contacts d'urgence | `Dependent`, `EmergencyContact` | Ayants droit datés (naissance, à charge jusqu'à…) ; nombre d'enfants à charge calculé à une date (sert à la paie et aux congés) | Liens de parenté ; P : âge limite d'un enfant à charge (pack) | 32, 33 |
| SD05 | Contrats et avenants | `Contract`, `ContractType`, `ContractAmendment`, `ContractSuspension`, `WorkSchedule` (référence à l'horaire de 33 si installé, sinon temps de travail en heures) | Brouillon → signé → en vigueur → terminé ; un seul contrat en vigueur par employé et entité ; contrôles CDD et essai ; avenants datés qui produisent des « conditions en vigueur à une date » ; numérotation | Types (pack) ; P : gabarits, alertes J-n | 32 (conditions), 33 (horaire), 121 (PDF) |
| SD06 | Entrée | `Hire` (mouvement d'embauche), `ChecklistTemplate`, `ChecklistRun`, `ChecklistItem` | Embauche directe ou depuis 34 ; contrôle des pièces exigées ; checklist (déclaration CNPS, visite médicale, matériel, compte) ; création facultative du compte utilisateur | Modèles de checklist par type | 34 (`recruitment.hired`), 12 Tâches (si installé), users |
| SD07 | Carrière et affectations | `Assignment`, `CareerMovement`, `MovementType` | Mutation, promotion, reclassement, changement d'échelon, détachement, intérim, mutation inter-entités ; date d'effet ; validation pour les mouvements sensibles ; historique complet | Types de mouvement ; P : validation requise par type | 16 Workflows ; 32 (changement de salaire) ; 78 |
| SD08 | Sortie | `Exit`, `ExitReason`, checklist de sortie | Notification → préavis → sortie effective ; contrôles (maternité, essai) ; certificat de travail ; demande de solde à la paie ; désactivation du compte ; réembauchable oui/non | Motifs (pack), règles de préavis | 32 (solde), users, 33 (fin des droits) |
| SD09 | Pièces du dossier | `EmployeeDocument`, `DocumentType`, `DocumentRequirement` | Pièces exigées par type d'employé, type de contrat, nationalité ; complétude du dossier en % ; expiration et alerte ; fichiers protégés (T12) ou dans 14 | Types de pièces livrés ; P : alerte J-n | 14 (`hr_documents`) |
| SD10 | Métadonnées | `MetadataDefinition`, `EmployeeTypeMetadataProfile` | Champs propres à un type d'employé, validés dynamiquement (T2) | Définis par l'administrateur | Omni Studio (81) |
| SD11 | Registres et déclarations | — (rapports figés) `RegisterSnapshot` | Registre du personnel horodaté ; DSMO ; attestations (de travail, de salaire en lien avec 32) | Modèles du pack | 121 (PDF) |
| SD12 | Gestion déléguée | `HrScope` (gestionnaire RH ↔ unités ou entités gérées) | Un gestionnaire RH ne voit que les employés de son périmètre ; délégation datée | — | Noyau (droits) |
| SD13 | Données personnelles | `AccessLog` (consultation des champs sensibles), `RetentionRule` | Journal des consultations sensibles ; anonymisation après la durée de conservation ; export du dossier pour demande d'accès | P : durées par catégorie | 125, 6 Audit |
| SD14 | Interopérabilité | Importeurs et exportateurs | Import Excel (employés, contrats, ayants droit) avec simulation ; export HR Open Standards JSON, CSV, Excel ; DSMO ; API et événements | Modèles d'import | 32, 33, 34, 78, 128, 129 |
| SD15 | Pilotage | Indicateurs calculés | Effectif, ETP, entrées / sorties, rotation, ancienneté, âges, sexe, nationalité, CDD arrivant à échéance, dossiers incomplets, postes vacants | P : définition de l'ETP | 37 Tableaux de bord |
| SD16 | Exploitation | `defaults.py`, commandes | Valeurs par défaut idempotentes selon le pack et la langue ; purge ; recalcul des statuts | — | Registre (3) |

---

## 6. Test de profondeur

| Contrôle | Résultat |
|----------|----------|
| D01–D18 couvertes ou exclues avec raison | ✅ D06 exclue (physique → 14 Archivage), D09 réduite aux actions groupées (justifié) |
| Chaque SD a référentiel ou paramètre, cycle de vie, rapport, import ou export | ✅ (SD10, SD12, SD13 : cycle de vie simple, création → archivage, justifié par leur nature de configuration) |
| Matrice de conformité sans élément non décidé | ✅ (2 exclusions justifiées, éléments ⚠ à vérifier avant l'étape 3) |
| Comparaison sans manque non justifié | ✅ |
| Ordre de grandeur | ✅ ~34 classes : Job, JobFamily, IscoOccupation, CollectiveAgreement, PayGrade, ProbationRule, NoticeRule, Employee, EmployeeType, BankAccount, Identity, Dependent, EmergencyContact, Contract, ContractType, ContractAmendment, ContractSuspension, Assignment, CareerMovement, MovementType, Exit, ExitReason, ChecklistTemplate, ChecklistTemplateItem, ChecklistRun, ChecklistItem, EmployeeDocument, DocumentType, DocumentRequirement, MetadataDefinition, EmployeeTypeMetadataProfile, RegisterSnapshot, HrScope, AccessLog, RetentionRule + listes (situation matrimoniale, niveau d'études, lien de parenté) |

**Test réussi.**

## 7. Points à vérifier avant l'étape 3 (⚠)

1. Code du travail camerounais : durée maximale et renouvellement des CDD, durées d'essai par catégorie, préavis par ancienneté, mentions et visa du contrat, forme du registre de l'employeur.
2. Délai de la déclaration d'embauche à la CNPS.
3. Format actuel de la DSMO.
4. Référence exacte de la loi camerounaise sur la protection des données personnelles et ses durées.

Ces valeurs iront dans le pack (`pack_cm` / `payroll_cm`) avec leur source et leur date d'effet, et pourront être vérifiées par une recherche documentaire si vous le souhaitez.

## 8. Décision demandée

Ce référentiel limite le module aux sous-domaines SD01–SD16. Deux choix structurants sont à confirmer :
- **Fonctions exercées par intérim** dans `hr` (SD07) plutôt que dans le noyau ;
- **Checklists d'entrée et de sortie** internes au module, branchées sur 12 Tâches seulement si installé.
