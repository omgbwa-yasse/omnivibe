# 31 Dossiers RH — Spécification de la configuration

Statut : **implémenté** (21/12/2026). Source de vérité : `omni_manifest.yaml`.

## 1. Paramètres

Résolution : entité → organisation → pack pays (si l'entité n'a rien réglé) → défaut du module. Modifiables par `hr.admin`.

| Code | Clé | Libellé | Type | Défaut | Validation | Effet | Verrou après usage |
|------|-----|---------|------|--------|------------|-------|--------------------|
| P01 | `numbering.employee_pattern` | Format du matricule | Gabarit | `MAT-{SEQ:5}` | contient `{SEQ}` | F03 | Oui |
| P02 | `numbering.contract_pattern` | Format du n° de contrat | Gabarit | `CT-{YYYY}-{SEQ:5}` | contient `{SEQ}` | F06 | Oui |
| P03 | `alerts.fixed_term_days` | Alerte avant fin de CDD (jours) | Entier | 30 | 0–365 | N05 | Non |
| P04 | `alerts.document_days` | Alerte avant expiration d'un document | Entier | 30 | 0–365 | N07 | Non |
| P05 | `alerts.probation_days` | Alerte avant fin d'essai | Entier | 15 | 0–90 | N04 | Non |
| P06 | `probation.auto_confirm` | Confirmation automatique de l'essai | Booléen | Oui | — | RG12 | Non |
| P07 | `seniority.rehire_keeps` | Réembauche : ancienneté conservée | Booléen | Non | — | RG20 | Non |
| P08 | `hire.propose_user_account` | Proposer un compte utilisateur à l'embauche | Booléen | Oui | — | F10 | Non |
| P09 | `hire.declaration_days` | Délai de déclaration d'embauche | Entier | 8 (pack CM) | 0–60 | Check-list | Non |
| P10 | `amendment.requires_approval` | Avenants soumis à approbation | Booléen | Oui | — | F07 | Non |
| P11 | `movement.approval_kinds` | Mouvements soumis à approbation | Choix multiple | promotion, regrading, secondment, inter_entity | — | F11 | Non |
| P12 | `documents.block_on_missing` | Bloquer l'activation si pièce obligatoire manquante | Booléen | Oui | — | RG25 | Non |
| P13 | `exit.account_disable_days` | Désactivation du compte après sortie (jours) | Entier | 0 | 0–90 | F14 | Non |
| P14 | `documents.allowed_extensions` | Extensions autorisées | Texte | `pdf,jpg,jpeg,png` | liste | F16 | Non |
| P16 | `alerts.fixed_term_repeat` | Répéter l'alerte de fin de CDD | Booléen | — | — | N05 | Non |
| P17 | `privacy.anonymize_after_years` | Anonymisation après sortie (ans) | Entier | 5 | 1–100 | F21 | Non |
| P18 | `privacy.register_keep_years` | Conservation du registre (ans) | Entier | 30 | ≥ P17 | F20 | Non |
| P19 | `fte.weekly_hours` | Durée hebdomadaire d'un temps plein | Décimal | 40 | > 0 | R03 | Non |
| P20 | `jobs.isco_required` | Code CITP obligatoire sur les emplois | Booléen | — | — | RG03 | Non |
| P21 | `agreement.default` | Convention collective par défaut | Référence | — | — | F06 | Non |
| P22 | `salary.minimum_policy` | Salaire sous le minimum de la grille | Choix (warn, block) | block | — | RG10 | Non |
| P23 | `age.minimum` | Âge minimum d'embauche | Entier | 14 (pack CM) | — | RG06 | Non |
| P24 | `dependents.child_age_limit` | Âge limite d'un enfant à charge | Entier | 18 | — | RG08 | Non |
| P25 | `dependents.school_age_limit` | Âge limite d'un enfant scolarisé | Entier | 21 | — | RG08 | Non |
| P26 | `dependents.max_spouses` | Nombre maximal de conjoints | Entier | 1 (4 pack CM) | — | RG09 | Non |
| P27 | `contract.visa_for_foreigners` | Visa du contrat des étrangers | Booléen | Non (Oui pack CM) | — | RG11 | Non |
| P28 | `reports.age_bands` | Tranches d'âge de la pyramide | Texte | `25,35,45,55` | entiers croissants | R04 | Non |
| P29 | `documents.max_size_mb` | Taille max d'un document (Mo) | Entier | 10 | 1–100 | F16 | Non |
| P30 | `age.majority` | Âge de la majorité | Entier | 18 (21 pack CM) | — | RG07 | Non |

P15 a été retiré à l'étape 2 (fusionné dans P11).

## 2. Listes de valeurs (installées par `defaults.install`)

| Liste | Modèle | Valeurs livrées | Règles |
|-------|--------|-----------------|--------|
| Familles d'emplois, emplois | `JobFamily`, `Job` | aucune (propres au client) | CITP à 4 chiffres (P20) |
| Conventions collectives, grilles | `CollectiveAgreement`, `PayGrade` | aucune | grille datée, échelon suivant |
| Types d'employés | `EmployeeType` | EMP, CADRE… | archivables |
| Types de contrat | `ContractType` | pack : CDI, CDD (24 mois, 1 renouvellement), TT, APP, STG | nature, durée max, renouvellements, visa |
| Règles d'essai | `ProbationRule` | pack : CDI 6 mois renouvelable 1 fois, CDD 1 mois | |
| Règles de préavis | `NoticeRule` | pack : 15 j, 30 j (≥ 12 mois), 60 j (≥ 60 mois) | par ancienneté |
| Motifs de suspension | `SuspensionReason` | pack, dont maternité et accident du travail protégés | |
| Motifs de sortie | `ExitReason` | pack : 11 motifs | préavis, motif écrit, indemnité, protection |
| Types de documents, exigences | `DocumentType`, `DocumentRequirement` | pack : 13 types ; CNI bloquante | expiration, confidentialité |
| Check-lists | `ChecklistTemplate`, `…Item` | ONBOARD, OFFBOARD | délai par tâche |
| Métadonnées | `MetadataDefinition` | aucune | patron T2 |

Toutes : suppression refusée si utilisée (`guards.py`), archivage autorisé, objets `is_system` protégés.

## 3. Séquences

| Séquence | Gabarit | Remise à zéro | Portée | Sans trou |
|----------|---------|---------------|--------|-----------|
| `hr_employee` | P01 | jamais | entité | Oui |
| `hr_contract` | P02 | annuelle | entité | Oui |

## 4. Modèles de documents (module 121)

`hr_contract` (contrat de travail), `hr_work_certificate` (certificat de travail), `hr_attestation` (attestation d'emploi). Variables : voir `templates_def.context()`.

## 5. Postes livrés

`hr_officer`, `hr_manager`, `line_manager`, `director`, `hr_admin` : droits dans `permissions.DEFAULT_POSITIONS` (matrice de l'étape 2).

## 6. Contrôles « module configuré »

| # | Contrôle | Bloquant |
|---|----------|----------|
| C01 | Gabarits P01 et P02 valides | Oui |
| C02 | Au moins un type de contrat actif | Oui |
| C03 | Au moins un type d'employé actif | Oui |
| C04 | Au moins une unité active | Oui |
| C05 | Au moins un emploi défini | Non |
| C06 | Pack pays appliqué (règles légales) | Non |

## 7. Packs pays

`country_packs/cm/hr.py` fournit les valeurs par défaut de P09, P23–P27, P30 et les listes ci-dessus. **Toutes les valeurs sont marquées VERIFY** et doivent être relues par un juriste avant production.

## 8. Valeurs par défaut idempotentes

`python manage.py hr_defaults --entity <code>` ou `POST /api/v1/hr/config/defaults` : crée ce qui manque, ne modifie que les champs vides, renvoie les compteurs.
