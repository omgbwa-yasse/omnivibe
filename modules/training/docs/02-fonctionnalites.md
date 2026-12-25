# 129 Formation et compétences — Étape 2 : spécification fonctionnelle détaillée

Statut : **validé** (22/12/2026). Suit `01b-referentiel.md` (décisions D1–D5 validées).

## 2.1 Arbre des fonctionnalités

| Code | Fonctionnalité | SD | MoSCoW | Cible |
|------|----------------|----|--------|-------|
| F01 | Référentiel de compétences (familles, compétences, échelles de niveaux) | SD01 | Doit | MVP |
| F02 | Import de compétences (CSV, compatible ESCO) | SD01 | Devrait | MVP |
| F03 | Profils de compétences par emploi | SD02 | Doit | MVP |
| F04 | Écarts salarié × emploi et matrice de polyvalence | SD02 | Doit | MVP |
| F05 | Compétences des salariés : évaluation, historique, propositions | SD03 | Doit | MVP |
| F06 | Organismes et formateurs | SD04 | Doit | MVP |
| F07 | Catalogue de formations | SD04 | Doit | MVP |
| F08 | Types d'habilitation et habilitations à échéance | SD06 | Doit | MVP |
| F09 | Recyclage automatique et alertes d'échéance | SD06 | Doit | MVP |
| F10 | Interface publique `has_qualification` / `qualifications_of` (78, 128) | SD06 | Doit | MVP |
| F11 | Besoins de formation (5 origines) et demande du salarié | SD05 | Doit | MVP |
| F12 | Plan annuel et budget | SD05 | Doit | MVP |
| F13 | Sessions et créneaux | SD07 | Doit | MVP |
| F14 | Inscriptions, liste d'attente, désistement, convocation | SD07 | Doit | MVP |
| F15 | Émargement et clôture de session | SD07 | Doit | MVP |
| F16 | Coûts et financement de session | SD07 | Devrait | MVP |
| F17 | Évaluation à chaud | SD08 | Doit | MVP |
| F18 | Évaluation à froid par le manager | SD08 | Devrait | MVP |
| F19 | Attestations PDF numérotées avec empreinte | SD08 | Doit | MVP |
| F20 | Plans de développement individuels | SD09 | Devrait | MVP |
| F21 | Espace salarié : mes formations, mes compétences, catalogue | SD03–SD09 | Doit | MVP |
| F22 | Rapports et exports | SD10 | Doit | MVP |
| F23 | Valeurs par défaut idempotentes | — | Doit | MVP |
| F24 | Historique de formations importé (reprise) | SD07 | Devrait | MVP |
| F25 | Attestation vérifiable (Open Badges) | SD08 | Pourrait | 0.2 |
| F26 | E-learning, entretiens annuels, fonds de formation | — | Ne fera pas | Add-ons |

## 2.2 Grille standard

Objets : **Skill** (et familles, échelles), **Course**, **Session**, **Enrollment**, **Qualification**, **TrainingNeed**, **TrainingPlan**.

| # | Skill | Course | Session | Enrollment | Qualification | Need / Plan |
|---|-------|--------|---------|------------|---------------|-------------|
| S01 Création | Code unique, famille, échelle | Code, titre, durée, modalité | Formation, dates, lieu, capacité ; créneaux générés | Depuis la session, un besoin ou en masse | Auto à la réussite ou saisie (preuve) | Besoin : salarié, formation ou compétence, origine ; plan : année |
| S02 Modification | Libre | Libre ; durée figée pour les sessions closes | Verrouillée après clôture | Statut par actions | Échéance recalculée si type modifié ? **Non** : figée à la délivrance | Plan figé après clôture |
| S03 Duplication | Non | Oui (copie sans sessions) | Oui (nouvelles dates) | Non | Non | Plan : copie de N vers N+1 (lignes non réalisées) |
| S04 Archivage | Oui | Oui | Non (annulation) | Non | Non | Besoin : rejet |
| S05 Suppression | T6 : si inutilisé | T6 | Brouillon seulement | Non (désistement) | Non (révocation motivée) | Besoin ouvert seulement |
| S06 Numérotation | Code saisi | Code saisi | `SES-{YYYY}-{SEQ:4}` (P) | — | — | Attestations : `ATT-{YYYY}-{SEQ:5}` sans trou |
| S07 Listes | Arbre par famille | Filtres catégorie, modalité, interne | Calendrier et liste, filtres statut, période | Par session, par salarié | Filtre « expire sous N jours » | Kanban des besoins par statut |
| S08 Vues enregistrées | Filtres dans l'URL | idem | idem | — | idem | idem |
| S09 Recherche | Code, libellé | Titre, mots de l'objectif | Formation, lieu | Salarié | Salarié, type | Salarié |
| S10 Actions groupées | — | — | — | Inscription en masse, émargement en masse | — | Arbitrage en masse (approuver, rejeter, inscrire au plan) |
| S11 Import | F02 (simulation) | Non | Non | F24 historique (simulation) | Via F24 | Non |
| S12 Export | CSV | CSV | CSV, iCalendar | CSV (liste d'émargement) | CSV | CSV |
| S13 Pièces jointes | — | Supports de cours | Feuille d'émargement signée, devis | — | Preuve externe | — |
| S14 Discussion | Non | Non | Non | Non | Non | Commentaire de décision |
| S15 Historique | Audit | Audit | Audit | Audit + étapes horodatées | Audit | Audit |
| S16 Rappels | — | — | Relance J-P inscrits | Relance évaluation | Échéances | — |
| S17 Notifications | — | — | N02, N03 | N01, N04 | N05, N06 | N01, N07 |
| S18 Impression | — | Fiche formation | Liste d'émargement PDF | Convocation | — | Attestation PDF |
| S19 Étiquettes | Famille | Catégorie | — | — | Type | Origine, priorité |
| S20 Champs perso | Studio | Studio | Studio | — | — | — |
| S21 Validation | — | — | — | — | — | Circuit salarié → manager (P) → RF |
| S22 Multi-entité | Entité | Entité | Entité, pas de partage (D4) | Même entité (RG10) | Entité du salarié | Entité |
| S23 Devise / langue | — | Coût en devise de l'entité | Coûts | — | — | Budget |
| S24 Portail | — | Catalogue visible du salarié (P) | Sessions ouvertes | Mes inscriptions | Mes habilitations | Mes demandes |
| S25 Rapports | R04 | R01 | R01, R02 | R02 | R05 | R01 |
| S26 Planifiées | — | — | Clôture rappel | Relances | Échéances, recyclage | — |
| S27 API / événements | Oui | Oui | `training.session_closed` | `training.enrollment_*` | `training.qualification_*` | `training.need_*` |
| S28 MCP | Lecture | Lecture | Lecture | — | Lecture | — |
| S29 Données perso | — | — | — | Évaluations visibles salarié, manager, RF | Conservées P ans après sortie | — |
| S30 Hors-ligne | Non | Non | Non (émargement en ligne) | Non | Non | Non |
| S31 Accessibilité | Oui | Oui | Oui | Oui | Oui | Oui |
| S32 Type configurable | Échelle par famille | Catégorie, modalité | — | — | **QualificationType (T1)** | Origine |
| S33 Métadonnées | Non | Non | Non | Non | Non | Non |
| S34 Emplacement | — | — | Lieu texte | — | — | — |
| S35 Mouvements | — | — | — | **T4** : inscrit, en attente, désisté, remplacé, présent, réussi | — | — |
| S36 Panier | Non | Non | Non | Sélection pour inscription en masse | Non | Non |
| S37 Garde-fou | Oui | Oui | Close non supprimable | Non supprimable | Non supprimable | Plan clos non supprimable |
| S38 Versions | Non | Non | Non | Non | Non | Non |
| S39 Signature | Non | Non | Non | Non | Non | Attestation : empreinte (T8 simplifié) |
| S40 Interop | CSV ESCO | — | iCalendar | — | — | — |
| S41 Indexation | Famille | Compétences visées | — | — | — | — |
| S42 Quotas | Non | Non | Non | Non | Non | Non |

## 2.3 Fiches

### F01 — Référentiel de compétences

Familles (technique, managériale, sécurité, langues, comportementale) ; échelle de niveaux par famille (défaut : 1 Notions, 2 Pratique, 3 Maîtrise, 4 Expert) ; compétence : code, libellé, famille, description, `external_uri` (ESCO), active.
**Règles** : RG01, RG02. **Droits** : `training.manage_reference`.
**Critères**
- Étant donné une compétence utilisée dans un profil, quand on la supprime, alors c'est refusé et on propose de l'archiver.
- Étant donné une échelle déjà utilisée par des évaluations, quand on retire un niveau, alors c'est refusé (RG02).

### F02 — Import de compétences

CSV `code;libelle;famille;description;uri` ; simulation obligatoire puis import ; les codes existants sont complétés, jamais écrasés.
**Critère** : un fichier avec une famille inconnue est rejeté ligne par ligne avec rapport, sans rien écrire.

### F03 — Profils par emploi

Pour un `hr.Job` : liste de compétences, niveau requis, critique (oui/non), habilitations obligatoires (types).
**Critère** : un emploi avec une habilitation obligatoire fait apparaître dans R05 chaque titulaire qui ne la détient pas ou plus.

### F04 — Écarts et polyvalence

Écart = niveau requis − niveau détenu (0 si non requis). Matrice de polyvalence : unité × compétences, cellule = niveau, couleur selon écart. Action « créer les besoins » depuis les écarts critiques (origine `gap`, RG06 : pas de doublon de besoin ouvert).
**Critère** : un salarié requis niveau 3 et détenant 1 sur une compétence critique apparaît en rouge et génère un besoin unique même si l'action est relancée.

### F05 — Compétences des salariés

`SkillAssessment` daté : niveau, source (`manager`, `training`, `self`, `import`), évaluateur, commentaire. Le niveau courant (`EmployeeSkill`) est le dernier **validé**. Une auto-évaluation ou une proposition issue d'une formation reste `proposed` jusqu'à validation du manager (D1), sauf P04 = automatique.
**Règles** : RG03, RG04.
**Critères**
- Étant donné une session réussie visant « Excel niveau 3 », alors une proposition niveau 3 est créée pour le manager ; le niveau courant ne change qu'à sa validation.
- Étant donné P04 = automatique, alors le niveau courant passe à 3 à la clôture de la session.
- Un manager ne peut évaluer qu'un salarié de son périmètre (`hr.can_on_employee`).

### F06 — Organismes et formateurs

Organisme : nom, contact, n° d'agrément et date de fin (N10), actif. Formateur : employé interne **ou** externe (nom, organisme). Alerte si l'agrément d'un organisme expire avant une session prévue (A, non bloquant).

### F07 — Catalogue

Formation : code, titre, catégorie, interne/externe, organisme, modalité (présentiel, distanciel, mixte, en poste), durée en heures, objectifs, programme, prérequis, public, coût par participant, compétences visées et niveau atteint, type d'habilitation délivrée, seuil de réussite (présence minimale %, note minimale), questionnaire à chaud, visible des salariés (P).
**Critère** : une formation qui délivre une habilitation crée l'habilitation à la clôture pour chaque inscrit réussi.

### F08 — Habilitations

Type : code, libellé, validité en mois (vide = permanente), préavis de recyclage (jours), formation de recyclage, bloquant (D2), active. Habilitation : salarié, type, obtenue le, expire le (calculée, figée), source (session, externe avec preuve), statut (valide, expirée, révoquée avec motif).
**Règles** : RG07, RG08.
**Critères**
- Étant donné un type valide 24 mois, une habilitation obtenue le 01/03/2026 expire le 28/02/2028.
- Une révocation exige un motif et émet `training.qualification_revoked`.

### F09 — Recyclage et alertes

Tâche quotidienne : à J-préavis, besoin de recyclage créé (origine `regulatory`, RG06) + N05 au salarié, au manager et au RF ; à l'échéance, statut `expired` + événement `training.qualification_expired` + N06.
**Critère** : relancée deux fois le même jour, la tâche ne crée ni besoin ni notification en double.

### F10 — Interface publique

`has_qualification(employee_id, code, on) -> bool` (valide à la date, non révoquée) ; `qualifications_of(employee_id, on)` ; `qualification_type(code) -> {blocking, label}`. Décision D2 : le module 78 rend sa règle RG11 **bloquante** quand le type est `blocking`, avertissement sinon (modification de 78 incluse dans ce module).
**Critère** : affecter dans le planning un salarié dont l'habilitation bloquante a expiré la veille est refusé.

### F11 — Besoins et demandes

Origines : `gap` (F04), `manager`, `employee` (demande), `regulatory` (F09), `project`. Statuts : `requested → manager_approved → approved → planned → done` ou `rejected` (motif). Circuit : salarié → manager (si P05) → responsable formation (D5). Le RF peut aussi créer un besoin directement approuvé.
**Critères**
- Étant donné P05 = oui, une demande d'un salarié passe d'abord par son manager ; un autre manager ne peut pas la valider.
- Un rejet exige un motif et notifie le demandeur (N01).

### F12 — Plan annuel

Plan par entité et année : statut `draft → approved → closed`. Lignes : formation, nombre de places, budget prévu, besoins rattachés. Suivi : prévu / engagé (sessions planifiées) / réalisé (sessions closes, coûts réels). Clôture : figée ; copie des lignes non réalisées vers N+1.
**Règles** : RG11. **Critère** : un plan clos refuse toute modification ; R01 donne 100 % des montants réalisés égaux à la somme des coûts des sessions closes.

### F13 — Sessions

Session : formation, plan (facultatif), dates, lieu, formateurs, capacité min et max, statut `draft → open → confirmed → held → closed` ou `cancelled` (motif). Créneaux générés (demi-journées des jours ouvrés, P) puis modifiables. Exports iCalendar ; si 10 Calendrier est installé, événement publié.
**Critère** : annuler une session confirmée notifie tous les inscrits (N03) et remet leurs besoins à l'état `approved`.

### F14 — Inscriptions

Statuts : `registered`, `waitlisted`, `withdrawn`, `attended`, `passed`, `failed`, `no_show`. Inscription par le RF (individuelle ou en masse), par le manager pour son équipe, par le salarié si P06. Au-delà de la capacité → liste d'attente ; un désistement promeut le premier en attente (RG09). Convocation N02 à la confirmation. Prérequis non remplis → avertissement.
**Règles** : RG09, RG10, RG12.
**Critères**
- Session de 10 places pleine : la 11e inscription est en attente ; au désistement d'un inscrit, elle passe inscrite et reçoit N02.
- Un salarié sorti ou d'une autre entité ne peut pas être inscrit.
- Un salarié en absence approuvée (33) sur les dates reçoit un avertissement.

### F15 — Émargement et clôture

Émargement par créneau (présent, absent, excusé), en masse. Clôture de session (état `held`) : taux de présence = créneaux présents / créneaux ; réussi si ≥ seuil de présence **et** note ≥ seuil (si note saisie), sinon échoué ; `no_show` si aucun créneau. Effets : habilitations délivrées (F08), propositions de compétences (F05), besoins `done`, attestations (F19), heures comptées.
**Événement** : `training.session_closed`. **Règle** : RG13.
**Critère** : seuil 80 %, 4 créneaux, 3 présents → 75 % → échoué, aucune habilitation.

### F16 — Coûts et financement

Coûts de session : nature (pédagogie, déplacement, hébergement, salle, autre), montant prévu et réel ; financement : organisme financeur, montant pris en charge. Coût par participant = coût réel net / participants présents.

### F17 / F18 — Évaluations

À chaud : questionnaire de la formation, ouvert au participant à la clôture, relance N04 à J+P ; notes 1–5 et texte libre ; anonymisé dans les rapports si P08. À froid : questionnaire « transfert » au manager J+P09 après la session ; il peut y valider ou corriger le niveau de compétence proposé.
**Critère** : un participant ne peut répondre qu'une fois et seulement s'il était présent.

### F19 — Attestations

PDF par inscrit réussi (ou présent si la formation n'a pas de seuil de réussite) : numéro sans trou `ATT-{YYYY}-{SEQ:5}`, salarié, formation, dates, durée, organisme, empreinte SHA-256. Régénérable (même numéro). Téléchargeable par le salarié.

### F20 — Plans de développement individuels

Plan : salarié, période, objectifs (texte, compétence cible et niveau, échéance) ; actions (formation → besoin créé, tutorat, mission, lecture), statut. Visible du salarié et du manager.

### F21 — Espace salarié

Mes formations (inscriptions, convocations, attestations), mes habilitations et échéances, mes compétences et écarts avec mon emploi, catalogue et demande (F11), mes évaluations à remplir, mon plan de développement.

### F22 — Rapports

Voir 2.6. Exports CSV.

### F23 — Valeurs par défaut

Familles, échelle à 4 niveaux, catégories, questionnaire à chaud standard (6 questions), types d'habilitation exemples **inactifs** (secourisme 24 mois, électrique 36, hauteur 36, engins 60 ; durées marquées VERIFY), séquences. Idempotent.

### F24 — Reprise de l'historique

CSV `matricule;code_formation;date_debut;date_fin;heures;resultat;organisme` → sessions « historiques » closes, inscriptions et habilitations ; simulation obligatoire.

## 2.4 Règles de gestion

| Code | Règle | Paramètre | F |
|------|-------|-----------|---|
| RG01 | Code de compétence, formation, type unique par entité | — | F01, F07, F08 |
| RG02 | Niveau d'échelle utilisé non supprimable ; ordre des niveaux strict | — | F01 |
| RG03 | Niveau courant = dernière évaluation validée | — | F05 |
| RG04 | Proposition issue d'une formation validée par le manager, sauf P04 | P04 | F05 |
| RG05 | Écart = max(0, requis − détenu) | — | F04 |
| RG06 | Un seul besoin ouvert par salarié × formation (ou compétence) | — | F04, F09, F11 |
| RG07 | Échéance = obtention + validité en mois − 1 jour ; figée à la délivrance | — | F08 |
| RG08 | Habilitation valide à une date : obtenue ≤ date ≤ échéance, non révoquée | — | F10 |
| RG09 | Capacité max ; liste d'attente FIFO ; promotion automatique | P07 | F14 |
| RG10 | Inscrit = salarié actif de l'entité de la session | — | F14 |
| RG11 | Plan clos non modifiable ; un seul plan par année et entité | — | F12 |
| RG12 | Inscription impossible sur session `held`, `closed`, `cancelled` | — | F14 |
| RG13 | Réussite = présence ≥ seuil et note ≥ seuil | P03 | F15 |
| RG14 | Session close non modifiable, émargement figé | — | F15 |
| RG15 | Évaluation : une par participant présent | — | F17 |
| RG16 | Numérotation des attestations sans trou | P02 | F19 |
| RG17 | Sortie d'un salarié (`hr.exit_confirmed`) : inscriptions futures désistées, besoins ouverts rejetés « sortie » | — | — |

## 2.5 Notifications

| Code | Événement | Destinataires | Canal |
|------|-----------|---------------|-------|
| N01 | Besoin à valider / validé / rejeté | Manager ou RF / demandeur | In-app, email |
| N02 | Convocation (inscription confirmée) | Inscrit, manager | In-app, email + .ics |
| N03 | Session annulée ou dates modifiées | Inscrits, formateurs | In-app, email |
| N04 | Évaluation à remplir (relance J+P) | Participant ; manager pour l'évaluation à froid | In-app |
| N05 | Habilitation à échéance (J-préavis) | Salarié, manager, RF | In-app, email |
| N06 | Habilitation expirée | Salarié, manager, RF | In-app, email |
| N07 | Session sous le minimum de participants à J-P | RF | In-app |

## 2.6 Rapports

| Code | Rapport | Mesure |
|------|---------|--------|
| R01 | Réalisation du plan | Prévu / engagé / réalisé, places, budget, par catégorie |
| R02 | Heures et participants | Heures de formation, nb salariés formés, % effectif formé, heures par salarié (ISO 30414) |
| R03 | Écarts de compétences | Par emploi, unité, compétence ; taux de couverture des compétences critiques |
| R04 | Matrice de polyvalence | Unité × compétences |
| R05 | Habilitations | À échéance sous N jours, expirées, manquantes par rapport aux emplois |
| R06 | Coûts | Par formation, organisme, catégorie ; coût par participant et par heure |
| R07 | Satisfaction | Moyenne par question, formation, organisme, formateur |
| R08 | Historique individuel | Formations, heures, habilitations d'un salarié (export) |

## 2.7 Droits

| Action | Salarié | Manager | Formateur | Resp. formation | Admin formation |
|--------|---------|---------|-----------|-----------------|-----------------|
| Voir ses formations, compétences, habilitations | ✓ | ✓ | ✓ | ✓ | — |
| Demander une formation | ✓ (P) | ✓ | — | ✓ | — |
| Évaluer les compétences | auto-éval. | Son équipe | — | ✓ | — |
| Valider un besoin | — | Son équipe | — | ✓ | — |
| Gérer catalogue, sessions, inscriptions, plan | — | Inscrire son équipe | — | ✓ | — |
| Émarger | — | — | Ses sessions | ✓ | — |
| Clôturer une session | — | — | — | ✓ | — |
| Gérer habilitations | — | — | — | ✓ | — |
| Référentiels, paramètres | — | — | — | — | ✓ |
| Rapports | — | Son équipe | — | ✓ | — |

Permissions : `training.view`, `training.request`, `training.assess`, `training.manage`, `training.attend` (émargement), `training.report`, `training.manage_reference`, `training.admin`. Périmètre manager via `hr.can_on_employee`.
**Séparation** : aucune (domaine non financier). Postes livrés : `training_officer`, `training_admin` ; manager et salarié via les droits de base.

## 2.8 Paramètres pressentis

| Code | Paramètre | Défaut |
|------|-----------|--------|
| P01 | Séquence des sessions | `SES-{YYYY}-{SEQ:4}` |
| P02 | Séquence des attestations | `ATT-{YYYY}-{SEQ:5}` |
| P03 | Seuil de présence par défaut (%) | 80 |
| P04 | Compétences mises à jour automatiquement après formation | Non |
| P05 | Validation du manager pour les demandes | Oui |
| P06 | Auto-inscription des salariés aux sessions ouvertes | Non |
| P07 | Liste d'attente active | Oui |
| P08 | Évaluations à chaud anonymes dans les rapports | Oui |
| P09 | Délai de l'évaluation à froid (jours) | 90 |
| P10 | Relance de l'évaluation à chaud (jours) | 3 |
| P11 | Catalogue visible des salariés | Oui |
| P12 | Conservation des preuves après sortie (années) | 5 |
| P13 | Préavis par défaut des alertes d'échéance (jours) | 60 |
| P14 | Rappel aux inscrits avant session (jours) | 2 |
