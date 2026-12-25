# 129 Formation et compétences — Étape 3 : spécification de la configuration

Statut : **validé** (22/12/2026). Suit `02-fonctionnalites.md` (validé).

## 3.1 Paramètres du module

Portée : entité (cascade du noyau : entité → organisation → défaut). Modifiable par `training.admin`.

| Code | Clé | Libellé | Type | Défaut | Validation | Effet | Verrouillé après usage | Section |
|------|-----|---------|------|--------|------------|-------|------------------------|---------|
| P01 | `numbering.session_pattern` | Format du n° de session | Gabarit | `SES-{YYYY}-{SEQ:4}` | Contient `{SEQ}` | F13 | Non (s'applique aux suivantes) | Numérotation |
| P02 | `numbering.certificate_pattern` | Format du n° d'attestation | Gabarit | `ATT-{YYYY}-{SEQ:5}` | Contient `{SEQ}` | F19, RG16 | **Oui** (après la 1re attestation de l'année) | Numérotation |
| P03 | `session.attendance_threshold` | Seuil de présence par défaut (%) | Entier | 80 | 0–100 ; surchargé par formation | RG13 | Non | Sessions |
| P04 | `skills.auto_update` | Mise à jour automatique des compétences après formation | Booléen | Non | — | RG04, F05 | Non | Compétences |
| P05 | `requests.manager_approval` | Validation du manager pour les demandes | Booléen | Oui | — | F11 | Non | Demandes |
| P06 | `enrollment.self_service` | Auto-inscription des salariés aux sessions ouvertes | Booléen | Non | — | F14 | Non | Sessions |
| P07 | `enrollment.waitlist` | Liste d'attente | Booléen | Oui | — | RG09 | Non | Sessions |
| P08 | `evaluation.anonymous` | Évaluations à chaud anonymes dans les rapports | Booléen | Oui | — | R07 | Non | Évaluations |
| P09 | `evaluation.follow_up_days` | Délai de l'évaluation à froid (jours) | Entier | 90 | 0–365 ; 0 = désactivée | F18 | Non | Évaluations |
| P10 | `evaluation.reminder_days` | Relance de l'évaluation à chaud (jours) | Entier | 3 | 0–30 ; 0 = pas de relance | N04 | Non | Évaluations |
| P11 | `catalog.visible_to_employees` | Catalogue visible des salariés | Booléen | Oui | — | F21 | Non | Général |
| P12 | `retention.years_after_exit` | Conservation des preuves après sortie (années) | Entier | 5 | 1–50 | S29 | Non | Général |
| P13 | `qualifications.notice_days` | Préavis par défaut des alertes d'échéance (jours) | Entier | 60 | 1–365 ; surchargé par type | F09, N05 | Non | Habilitations |
| P14 | `session.reminder_days` | Rappel aux inscrits avant la session (jours) | Entier | 2 | 0–30 | N02 | Non | Sessions |
| P15 | `session.slot_hours` | Heures par demi-journée générée | Décimal | 3.5 | 1–12 | F13 (créneaux) | Non | Sessions |
| P16 | `session.min_participants_notice_days` | Alerte si minimum non atteint à J- | Entier | 7 | 0–60 | N07 | Non | Sessions |
| P17 | `templates.reviewed` | Modèles de convocation et d'attestation relus | Booléen | Non | — | C05 | Non | Impression |

## 3.2 Données de référence

| Liste | Valeurs livrées | Champs | Règles |
|-------|-----------------|--------|--------|
| Familles de compétences (`SkillFamily`) | Technique, Managériale, Sécurité, Langues, Comportementale | code, libellé, échelle, ordre, actif | T6 : archivable, non supprimable si utilisée |
| Échelles (`SkillScale` + `SkillLevel`) | « Standard 4 niveaux » : 1 Notions, 2 Pratique, 3 Maîtrise, 4 Expert | code, libellé ; niveau : rang, libellé, description | RG02 |
| Catégories de formation (`CourseCategory`) | Métier, Sécurité et réglementaire, Management, Bureautique et numérique, Langues, Intégration | code, libellé, couleur, ordre | T6 |
| Modalités | Présentiel, distanciel, mixte, en poste | Énumération fermée | — |
| Origines de besoin | Écart, manager, salarié, réglementaire, projet | Énumération fermée | — |
| Natures de coût | Pédagogie, déplacement, hébergement, salle, autre | Énumération fermée | — |
| Types d'habilitation (`QualificationType`) | Exemples **inactifs** : SST secourisme 24 mois, électrique 36, travail en hauteur 36, conduite d'engins 60 (durées VERIFY) | code, libellé, validité en mois, préavis, formation de recyclage, bloquant, actif, source, verify | T1, T6 |
| Questionnaire à chaud (`EvaluationForm`) | « Standard » : objectifs atteints, contenu, animation, organisation, utilité pour le poste (1–5), commentaire libre | code, libellé, type (à chaud / à froid), questions | T6 |
| Questionnaire à froid | « Transfert » : mise en pratique, effet sur le poste (1–5), commentaire, niveau de compétence constaté | idem | T6 |
| Organismes (`Provider`) | Aucun | nom, contact, n° et fin d'agrément, actif | T6 |

Livrées par `defaults.install(entity_id)` (T11), traduites selon la langue de l'entité.

## 3.3 Séquences

| Séquence | Gabarit | Remise à zéro | Portée | Sans trou |
|----------|---------|---------------|--------|-----------|
| `training.session` | P01 | Annuelle (`{YYYY}`) | Entité | Non |
| `training.certificate` | P02 | Annuelle | Entité | **Oui** (attribuée dans la transaction de clôture) |

Aperçu du prochain numéro affiché dans l'écran de configuration.

## 3.4 Modèles

| Modèle | Usage | Format | Variables |
|--------|-------|--------|-----------|
| `training_convocation` | N02 | Email, in-app, + .ics | `{{ employee.name }}`, `{{ course.title }}`, `{{ session.number }}`, `{{ session.dates }}`, `{{ session.place }}`, `{{ course.objectives }}`, `{{ course.prerequisites }}`, `{{ link }}` |
| `training_certificate` | F19 | PDF (module 121) | `{{ certificate.number }}`, `{{ employee.name }}`, `{{ employee.number }}`, `{{ course.title }}`, `{{ session.dates }}`, `{{ hours }}`, `{{ provider.name }}`, `{{ result }}`, `{{ hash }}`, `{{ entity.name }}` |
| `training_attendance_sheet` | Feuille d'émargement | PDF | session, créneaux, liste des inscrits |
| `training_cancelled` | N03 | Email, in-app | course, session, motif |
| `training_qualification_due` / `_expired` | N05, N06 | Email, in-app | employee, type, `{{ expires_on }}` |
| `training_need_decision` | N01 | In-app, email | need, décision, motif |

Au MVP, la mise en page PDF est codée (comme la paie) ; les textes passent par i18n. Modèles modifiables : 0.2 via le module 121.

## 3.5 Éléments livrés

- **Postes** : `training_officer` (view, request, assess, manage, attend, report), `training_admin` (view, manage_reference, admin). Manager et salarié : droits de base `training.view` et `training.request`, le périmètre manager venant de `hr.can_on_employee`. Formateur interne : `training.attend` limité à ses sessions.
- **Tableaux de bord** : responsable formation (R01, R05, sessions à venir, besoins à arbitrer) ; manager (écarts et habilitations de son équipe, besoins à valider).
- **Données de démonstration** : 10 compétences, 2 profils d'emploi, 4 formations, 2 sessions, un plan annuel.

## 3.6 Contrôles « module configuré »

| # | Contrôle | Vérification | Bloquant | Message |
|---|----------|--------------|----------|---------|
| C01 | Échelle de niveaux installée | Au moins une `SkillScale` avec ≥ 2 niveaux | Oui | « Installez les valeurs par défaut ou créez une échelle de niveaux. » |
| C02 | Gabarits de numérotation valides | `validate_pattern(P01, P02)` | Oui | « Le format du numéro doit contenir {SEQ}. » |
| C03 | Au moins une formation active au catalogue | `Course.active().exists()` | Non | « Le catalogue est vide. » |
| C04 | Au moins un responsable formation | `holders(entity, "training.manage")` | Oui | « Attribuez le poste de responsable formation. » |
| C05 | Modèles relus | P17 | Non | « Relisez la convocation et l'attestation. » |
| C06 | Types d'habilitation actifs confirmés | Aucun type actif marqué VERIFY | Non | « Confirmez la durée de validité des habilitations actives. » |
| C07 | Profils de compétences | Au moins un emploi (`hr.Job`) avec profil | Non | « Définissez les compétences requises d'au moins un emploi. » |

Exposés par `GET /api/v1/training/config` et lus par le registre.

## 3.7 Assistant de configuration

1. Contrôles bloquants (C01, C02, C04) avec bouton « Installer les valeurs par défaut ».
2. Paramètres essentiels (P03, P04, P05, P06, P13) pré-remplis.
3. Référentiels : familles, échelle, catégories ; import CSV de compétences (F02).
4. Habilitations : activer et confirmer les types utiles (C06).
5. Profils d'emploi (C07) et catalogue (C03).
6. Récapitulatif.

Au MVP, l'écran Configuration regroupe ces étapes dans cet ordre (comme la paie) ; l'assistant pas à pas est en 0.2.

## 3.8 Add-ons et packs pays

| Add-on | Ajoute | Contrôles |
|--------|--------|-----------|
| `training_elearning` | Contenus SCORM / xAPI, suivi de progression, modalité « en ligne » | Stockage configuré |
| `training_reviews` | Entretiens annuels, objectifs ; alimente `SkillAssessment` (source `review`) | Campagne définie |
| `training_fund` | Déclarations au fonds (FNE au Cameroun), dossiers de prise en charge | Pack pays présent |

Pack pays : aucun paramètre imposé au MVP ; le pack `cm` pourra livrer des types d'habilitation réglementaires datés et sourcés.

## 3.9 Transport

Export et import YAML de la configuration (paramètres, référentiels, types d'habilitation, questionnaires) : 0.2. Toute modification de paramètre est tracée par le noyau (`set_setting`).

## 3.10 Valeurs par défaut idempotentes

`defaults.install(entity_id)` : `get_or_create` par code ; complète les champs vides, n'écrase rien ; renvoie les compteurs ; appelée par la configuration, la commande `training_defaults` et l'activation du module.

## 3.11 Navigation

| Nœud | Route | Accès par défaut |
|------|-------|------------------|
| Formation → Mon espace | `/training` | Tous les salariés |
| Formation → Catalogue | `/training/catalog` | Tous (si P11), gestion : responsable |
| Formation → Sessions | `/training/sessions` | Responsable, formateur (ses sessions) |
| Formation → Besoins et plan | `/training/plan` | Manager (son équipe), responsable |
| Formation → Compétences | `/training/skills` | Manager, responsable |
| Formation → Habilitations | `/training/qualifications` | Manager, responsable |
| Formation → Rapports | `/training/reports` | Manager (son équipe), responsable |
| Formation → Configuration | `/training/config` | Administrateur formation |

## 3.12 Règles de référence

Codes de compétence, de formation et de type saisis (majuscules, chiffres, `_` et `-`, 2 à 30 caractères) ; numéros de session et d'attestation par séquence (3.3).

## 3.13 Modification du module 78 (décision D2)

`shifts/services/rules.py` RG11 : appelle `training.interface.qualification_type(code)` ; si le type est `blocking`, le problème devient bloquant, sinon reste un avertissement. Le module 78 garde son fonctionnement actuel si `training` n'est pas activé. Tests de 78 complétés.

## 3.14 Écarts entre la spécification et la version 0.1.0

- **Assistant pas à pas (3.7)** et **transport YAML (3.9)** : 0.2. L'écran Configuration regroupe contrôles, valeurs par défaut, paramètres et types d'habilitation.
- **Modèles (3.4)** : convocation et alertes passent par les notifications (événement `training.alert`, textes traduisibles) ; attestation et feuille d'émargement ont une mise en page fixe (`pdf.py`). Modèles modifiables : 0.2 via le module 121.
- **Rapports pour les managers** : réservés au droit `training.report` sur l'entité ; un manager à périmètre d'unité voit la matrice de polyvalence et les besoins de son équipe, pas encore les rapports filtrés.
- **Tableaux de bord et données de démonstration (3.5)** : non livrés.
