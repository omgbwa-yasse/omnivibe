# 34 Recrutement — Étape 2 : spécification fonctionnelle détaillée

Statut : **validé** (22/12/2026, « finalise tout »). Suit `01b-referentiel.md` (décisions D1–D5 validées).

## 2.1 Arbre des fonctionnalités

| Code | Fonctionnalité | SD | MoSCoW | Cible |
|------|----------------|----|--------|-------|
| F01 | Demandes de recrutement et approbation | SD01 | Doit | MVP |
| F02 | Offres d'emploi (création depuis une demande, statuts, date limite) | SD02 | Doit | MVP |
| F03 | Modèles de pipeline et étapes par offre | SD02, SD04 | Doit | MVP |
| F04 | Publication interne et candidature d'un salarié | SD02 | Doit | MVP |
| F05 | Fiche candidat unique, dédoublonnage, pièces | SD03 | Doit | MVP |
| F06 | Consentement et conservation (anonymisation) | SD03 | Doit | MVP |
| F07 | Candidatures : saisie, cooptation, import CSV | SD04 | Doit | MVP |
| F08 | Pipeline Kanban : mouvements d'étape tracés, actions groupées | SD04 | Doit | MVP |
| F09 | Refus motivé et désistement avec message | SD04, SD08 | Doit | MVP |
| F10 | Transfert d'une candidature vers une autre offre | SD04 | Devrait | MVP |
| F11 | Entretiens : planification, jury, invitation .ics, compte-rendu | SD05 | Doit | MVP |
| F12 | Grilles d'évaluation pondérées | SD06 | Doit | MVP |
| F13 | Évaluations du jury, avis masqués (D2), note globale | SD06 | Doit | MVP |
| F14 | Proposition d'embauche, approbation (D3), réponse du candidat | SD07 | Doit | MVP |
| F15 | Conversion en salarié + contrat brouillon (D1) | SD07 | Doit | MVP |
| F16 | Vivier de talents | SD08 | Devrait | MVP |
| F17 | Modèles de messages et historique des échanges | SD08 | Doit | MVP |
| F18 | Commentaires internes | SD04 | Devrait | MVP |
| F19 | Rapports et exports | SD09 | Doit | MVP |
| F20 | Valeurs par défaut idempotentes | — | Doit | MVP |
| F21 | Export des données d'un candidat (demande d'accès) | SD03 | Doit | MVP |
| F22 | Page carrière, extraction IA du CV, tests en ligne | — | Ne fera pas | Add-ons |
| F23 | Multidiffusion sur les sites d'emploi, export HR Open | — | Pourrait | 0.2 |

## 2.2 Grille standard

Objets : **Requisition**, **Opening**, **Candidate**, **Application**, **Interview**, **Evaluation**, **JobOffer**.

| # | Requisition | Opening | Candidate | Application | Interview | Evaluation | JobOffer |
|---|-------------|---------|-----------|-------------|-----------|------------|----------|
| S01 Création | Manager : emploi, unité, nb de postes, motif, contrat, salaire indicatif, date souhaitée | Depuis une demande approuvée (ou directe par le chargé, P) | Nom, email ou téléphone obligatoire, source | Candidat × offre, source, pièces | Candidature, date/heure, durée, lieu ou lien, jury | Jury d'un entretien ou de la candidature | Depuis l'étape « offre » |
| S02 Modification | Brouillon seulement | Libre sauf pipeline après 1re candidature | Libre ; verrouillée après anonymisation | Par actions | Avant la date | Avant envoi | Brouillon seulement |
| S03 Duplication | Oui | Oui (sans candidatures) | Non | Non (transfert F10) | Non | Non | Non |
| S04 Archivage | Annulation | Annulée / pourvue | Anonymisation | Clôture | Annulation | — | Retrait |
| S05 Suppression | Brouillon | Brouillon sans candidature | Non (anonymisation) | Non | Avant la date | Brouillon | Brouillon |
| S06 Numérotation | `DR-{YYYY}-{SEQ:4}` | `OF-{YYYY}-{SEQ:4}` | — | — | — | — | — |
| S07 Listes | Par statut | Par statut, unité | Recherche | **Kanban par étape**, liste | Agenda de la semaine | — | Par statut |
| S08 Vues enregistrées | Filtres URL | idem | idem | idem | — | — | — |
| S09 Recherche | Emploi | Titre, emploi | Nom, email, téléphone, mots du CV (texte saisi) | Candidat | — | — | — |
| S10 Actions groupées | — | — | Ajout au vivier | Déplacer, refuser avec message | — | — | — |
| S11 Import | — | — | Via candidatures | CSV `nom;prenom;email;telephone;source` (simulation) | — | — | — |
| S12 Export | CSV | CSV | Export individuel (F21) | CSV | .ics | — | — |
| S13 Pièces | Fiche de poste | — | CV, lettre, diplômes (PDF, DOC, images ; P taille max) | — | — | — | Lettre d'offre PDF |
| S14 Discussion | Commentaire de décision | — | — | Commentaires internes, mentions | Compte-rendu | — | — |
| S15 Historique | Audit | Audit | Audit (consultations de pièces) | Mouvements d'étape | Audit | Audit | Audit |
| S16 Rappels | — | Date limite | — | Candidature sans mouvement depuis P jours | Rappel J-1 | Relance évaluation | Date limite de réponse |
| S17 Notifications | N01 | N02 | — | N03 | N04 | N05 | N06, N07 |
| S18 Impression | — | Fiche d'offre | — | — | — | Synthèse | Lettre d'offre |
| S19 Étiquettes | Motif | — | Étiquettes libres | Source, motif de refus | — | — | — |
| S20 Champs perso | Studio | Studio | Studio | — | — | — | — |
| S21 Validation | Manager → RH → direction (si hors plan, P) | — | — | — | — | — | Approbation si > salaire indicatif (D3) |
| S22 Multi-entité | Entité | Entité | Entité | Entité | Entité | Entité | Entité |
| S23 Devise | Salaire | Salaire affiché (facultatif) | — | — | — | — | Salaire |
| S24 Portail | — | Interne : salariés | — | Salarié : ses candidatures internes | — | — | — |
| S25 Rapports | R04 | R01, R02 | — | R01, R03 | — | R05 | R04 |
| S26 Planifiées | — | Clôture à date limite (P) | Anonymisation | Relances | Rappels | Relances | Expiration |
| S27 API / événements | `recruitment.requisition_*` | `recruitment.opening_*` | — | `recruitment.application_moved` | — | — | `recruitment.hired` |
| S28 MCP | Lecture | Lecture | — | Lecture | — | — | — |
| S29 Données perso | — | — | **Consentement, 24 mois, anonymisation, export** | idem | idem | idem | idem |
| S30 Hors-ligne | Non | Non | Non | Non | Non | Non | Non |
| S31 Accessibilité | Oui | Oui | Oui | Kanban utilisable au clavier (sélecteur d'étape) | Oui | Oui | Oui |
| S32 Type configurable | Motif | Modèle de pipeline | — | — | Type d'entretien | — | — |
| S33 Métadonnées | Non | Non | Non | Non | Non | Non | Non |
| S34 Emplacement | — | Lieu texte | — | — | Lieu texte | — | — |
| S35 Mouvements | — | — | — | **T4 StageMove** | — | — | — |
| S36 Panier | Non | Non | Sélection → vivier | Sélection → actions groupées | Non | Non | Non |
| S37 Garde-fou | Approuvée non supprimable | Avec candidatures non supprimable | Non supprimable | Non supprimable | Passé non supprimable | Envoyée non supprimable | Envoyée non supprimable |
| S38–S39 | Non | Non | Non | Non | Non | Non | Non |
| S40 Interop | — | JSON schema.org (add-on) | — | CSV | iCalendar | — | — |
| S41 Indexation | — | — | Étiquettes | — | — | — | — |
| S42 Quotas | Non | Non | Taille des pièces (P) | Non | Non | Non | Non |

## 2.3 Fiches

### F01 — Demandes de recrutement

**Acteurs** : manager (crée), chargé de recrutement (valide), direction (approuve si hors plan).
**Déroulement** : le manager choisit l'emploi (`hr.Job`), l'unité, le nombre de postes, le motif (création, remplacement — salarié remplacé —, renfort, saisonnier), le type de contrat, le salaire indicatif, la date souhaitée, la justification ; il soumet. Le chargé valide ; si « hors plan » est coché ou le salaire dépasse la grille (P), la direction approuve. Approuvée → une offre peut être créée.
**Règles** : RG01, RG02. **Statuts** : `draft → submitted → hr_ok → approved` | `rejected` (motif) | `cancelled`.
**Critères**
- Étant donné une demande hors plan validée par le chargé, alors elle attend l'approbation de la direction et un chargé ne peut pas l'approuver lui-même.
- Un manager ne peut créer une demande que pour son unité.

### F02 — Offres

Titre, emploi et unité (repris de la demande), contrat, lieu, description, profil recherché, salaire affiché (facultatif), date limite, nombre de postes, publication interne (oui/non), chargé responsable, jury par défaut, grille par défaut. **Statuts** : `draft → published → paused → filled | cancelled`. Pourvue automatiquement quand le nombre d'embauches atteint le nombre de postes (RG10).
**Critère** : une offre de 2 postes passe « pourvue » à la 2e conversion ; les candidatures encore ouvertes sont signalées au chargé (pas refusées automatiquement).

### F03 — Pipelines

Modèle : étapes ordonnées avec un **rôle** : `screening`, `interview`, `test`, `offer`, `hired` (une seule étape `offer` et une seule `hired` par modèle). Copié sur l'offre à la création (RG03) ; modifiable tant qu'aucune candidature n'existe.
**Défaut livré** : Nouvelle → Présélection → Entretien RH → Entretien manager → Proposition → Embauché.

### F04 — Publication interne

Offre publiée en interne visible par les salariés de l'entité (onglet « Offres internes ») ; un salarié postule en un clic (sa fiche candidat est liée à son `Employee`). D5 : son manager est informé quand la candidature atteint une étape `interview` (P07), pas avant.

### F05 — Candidats

Champs : nom, prénoms, email, téléphone, ville, étiquettes, notes, salarié lié. **Aucun** champ âge, sexe, situation familiale, nationalité, religion (N3). Dédoublonnage : à la création, recherche par email (insensible à la casse) puis téléphone normalisé ; doublon → proposition de rattacher (RG04). Pièces : CV, lettre, diplôme ; types et taille max (P), stockage protégé, consultation tracée.
**Critère** : créer un candidat avec un email déjà connu (casse différente) propose la fiche existante ; forcer exige une confirmation tracée.

### F06 — Consentement et conservation

Consentement : date, origine (saisie, email, formulaire), texte accepté, durée. Toute activité (candidature, mouvement, message) met à jour `last_activity_at`. Tâche quotidienne : candidat sans candidature ouverte, sans embauche et inactif depuis P04 mois (24) → **anonymisé** (nom remplacé, coordonnées effacées, pièces supprimées, notes effacées ; statistiques conservées). Le vivier prolonge seulement avec un consentement « vivier » daté de moins de P04 mois.
**Règles** : RG05. **Critère** : un candidat refusé il y a 25 mois sans autre activité est anonymisé ; ses candidatures restent comptées dans R01.

### F07 — Candidatures

Création par le chargé (candidat existant ou nouveau), par **cooptation** (un salarié propose un candidat : source « cooptation », coopteur tracé), par import CSV (simulation), par le salarié lui-même (F04). Une seule candidature ouverte par candidat et offre (RG06). Offre non publiée ou date limite passée (P08) → refus sauf chargé.

### F08 — Pipeline

Kanban par offre ; déplacement d'étape (avant ou arrière) tracé : de, vers, qui, quand, commentaire (`StageMove`). Une candidature n'entre dans l'étape `offer` que via F14 et dans `hired` que via F15 (RG07). Actions groupées : déplacer, refuser avec message. Signalement des candidatures sans mouvement depuis P09 jours.
**Événement** : `recruitment.application_moved`.

### F09 — Refus et désistement

Refus : motif obligatoire (liste), message au candidat (modèle, modifiable avant envoi ; envoi facultatif seulement si P10 = non), ajout au vivier facultatif. Désistement : motif. Clôture → statut `rejected` / `withdrawn`, réouvrable par le chargé (tracé). **Règle** : RG08 — tout candidat clôturé reçoit une réponse (indicateur R01 « sans réponse »).
**Critère** : refuser 20 candidatures en masse avec le modèle « Après présélection » crée 20 messages et 20 mouvements.

### F10 — Transfert

Copie la candidature vers une autre offre ouverte (nouvelle candidature, source « transfert »), clôt l'originale en `transferred`, conserve les évaluations sur l'originale.

### F11 — Entretiens

Type (téléphone, visio, présentiel), date et heure, durée, lieu ou lien, jury (salariés ayant un compte), invitation .ics (jury et candidat — email du candidat via message). Conflit : un membre du jury déjà en entretien à ce créneau → avertissement. Rappel J-1 (N04). Compte-rendu après l'entretien ; statuts `planned → done | cancelled | no_show`.

### F12 — Grilles

Grille : critères (libellé, description, poids 1–5), échelle 1–5 ; liée à l'offre (copiée d'un modèle). Termes interdits (âge, sexe, religion, ethnie, enceinte, mariage…) signalés à la saisie d'un critère (avertissement, N3).

### F13 — Évaluations

Un évaluateur (jury de l'offre ou d'un entretien) note chaque critère et donne une **recommandation** (`strong_yes`, `yes`, `no`, `strong_no`) et un commentaire. Note globale = moyenne pondérée. D2 : tant qu'il n'a pas envoyé la sienne, un membre du jury ne voit ni notes ni recommandations des autres (P05) ; le chargé voit tout. Une évaluation envoyée n'est plus modifiable.
**Règles** : RG09. **Critères**
- Notes 4 (poids 2) et 2 (poids 1) → note globale 3,33.
- Membre du jury n'ayant pas évalué : la synthèse lui affiche « 2 évaluations masquées ».

### F14 — Proposition d'embauche

Depuis une candidature : salaire, date d'entrée, contrat, période d'essai, avantages, date limite de réponse ; lettre PDF (modèle). Si salaire > salaire indicatif de la demande (ou pas de demande), **approbation** par un détenteur de `recruitment.approve_offer` qui n'est pas le rédacteur (D3, SoD1). Statuts : `draft → pending_approval → approved → sent → accepted | declined | expired` | `withdrawn`. Envoi → candidature à l'étape `offer`.
**Critère** : un chargé qui a rédigé une proposition au-delà du salaire indicatif ne peut pas l'approuver ; un autre approbateur peut.

### F15 — Conversion en salarié

Proposition acceptée → action « Embaucher » : appelle `hr.interface.hire_candidate(...)` (D1) qui crée le salarié (brouillon) et un contrat brouillon (emploi, unité, contrat, salaire, date, essai) ; candidature → `hired`, lien vers le salarié ; offre pourvue si quota atteint (RG10) ; événement `recruitment.hired` ; N07 au gestionnaire RH. Candidat interne : pas de nouveau salarié, un **mouvement de carrière** est proposé (création via 31 hors MVP : notification seulement ⚠).
**Critère** : la conversion d'un candidat externe crée un salarié en brouillon et un contrat brouillon ; rien n'est activé.

### F16 — Vivier

Viviers nommés ; ajout manuel ou au refus ; consentement « vivier » requis (RG05) ; recherche ; proposer un candidat du vivier sur une offre (F07).

### F17 — Messages

Modèles (accusé de réception, refus après présélection, refus après entretien, invitation à entretien, proposition) avec variables `{{ candidate.first_name }}`, `{{ opening.title }}`, `{{ entity.name }}`, `{{ interview.date }}`. Envoi : email via le module de notifications / messagerie (5) ; si absent, message enregistré « à envoyer manuellement ». Historique par candidat.

### F18 — Commentaires

Commentaires internes sur une candidature, jamais visibles du candidat ; mentions `@` → notification.

### F19 — Rapports

Voir 2.6.

### F20 — Valeurs par défaut

Motifs, sources (Site carrière, Cooptation, Candidature spontanée, FNE, Réseau social, Cabinet, École, Interne), motifs de refus, pipeline standard, grille standard (5 critères), modèles de messages, séquences. Idempotent.

### F21 — Export d'un candidat

JSON et PDF lisible de tout ce qui concerne le candidat (fiche, consentements, candidatures, mouvements, messages ; évaluations du jury **exclues** sauf paramètre P11), tracé.

## 2.4 Règles de gestion

| Code | Règle | Paramètre | F |
|------|-------|-----------|---|
| RG01 | Demande : approbation direction si hors plan ou salaire > plafond | P02 | F01 |
| RG02 | Le chargé qui valide ne peut pas aussi approuver en direction | — | F01 |
| RG03 | Pipeline de l'offre figé après la 1re candidature ; une seule étape `offer` et `hired` | — | F03 |
| RG04 | Dédoublonnage email (insensible à la casse) puis téléphone normalisé | — | F05 |
| RG05 | Conservation : anonymisation après P04 mois d'inactivité sans candidature ouverte ni embauche ; vivier = consentement vivier valide | P04 | F06, F16 |
| RG06 | Une candidature ouverte par candidat × offre | — | F07 |
| RG07 | Étapes `offer` et `hired` atteintes seulement par F14 / F15 | — | F08 |
| RG08 | Toute clôture motivée ; message envoyé sauf P10 | P10 | F09 |
| RG09 | Note globale = Σ(note × poids) / Σ(poids) ; évaluation envoyée figée ; avis masqués (P05) | P05 | F13 |
| RG10 | Offre pourvue quand embauches = nombre de postes | — | F02, F15 |
| RG11 | Proposition > salaire indicatif → approbation par un autre que le rédacteur (SoD1) | — | F14 |
| RG12 | Conversion seulement depuis une proposition acceptée | — | F15 |
| RG13 | Pièces : types et taille autorisés | P06 | F05 |
| RG14 | Candidature sur offre non publiée ou échue refusée, sauf chargé | P08 | F07 |

## 2.5 Notifications

| Code | Événement | Destinataires |
|------|-----------|---------------|
| N01 | Demande soumise / validée / approuvée / refusée | Chargé, direction, manager |
| N02 | Offre publiée en interne ; date limite à J-3 | Salariés (si P12) ; chargé |
| N03 | Candidature reçue ; candidature interne à l'étape entretien (D5) | Chargé ; manager du salarié |
| N04 | Entretien planifié / rappel J-1 / annulé | Jury |
| N05 | Évaluation à rendre (après l'entretien) | Jury |
| N06 | Proposition à approuver ; acceptée / refusée | Approbateurs ; chargé, manager |
| N07 | Embauche : salarié et contrat brouillon à compléter | Gestionnaires RH (31) |

## 2.6 Rapports

| Code | Rapport | Mesure |
|------|---------|--------|
| R01 | Entonnoir par offre | Candidatures par étape, taux de passage, clôturées sans réponse |
| R02 | Délais | Délai demande → offre, offre → embauche (time to fill), durée moyenne par étape |
| R03 | Sources | Candidatures, entretiens, embauches par source ; coût par source si renseigné |
| R04 | Propositions | Envoyées, acceptées, refusées, taux d'acceptation ; écart au salaire indicatif |
| R05 | Jury | Évaluations rendues / attendues, délai de rendu |
| R06 | Qualité du recrutement | Embauchés : période d'essai confirmée / rompue (lue dans 31), % recrutement interne |

## 2.7 Droits

| Action | Manager | Membre du jury | Chargé de recrutement | Direction | Admin recrutement | Salarié |
|--------|---------|----------------|------------------------|-----------|-------------------|---------|
| Créer une demande | Son unité | — | ✓ | ✓ | — | — |
| Valider / approuver une demande | — | — | Valider | Approuver | — | — |
| Gérer offres, candidats, pipeline | Voir ses offres | — | ✓ | Voir | — | — |
| Évaluer | Ses offres | Ses offres / entretiens | ✓ | — | — | — |
| Proposition : rédiger / approuver | — | — | Rédiger | Approuver | — | — |
| Embaucher | — | — | ✓ | — | — | — |
| Postuler en interne, coopter | ✓ | ✓ | ✓ | ✓ | — | ✓ |
| Référentiels, paramètres | — | — | — | — | ✓ | — |
| Rapports | Ses offres | — | ✓ | ✓ | — | — |

Permissions : `recruitment.view`, `recruitment.request` (demande), `recruitment.manage`, `recruitment.evaluate`, `recruitment.approve_requisition`, `recruitment.approve_offer`, `recruitment.hire`, `recruitment.report`, `recruitment.manage_reference`, `recruitment.admin`. Le jury et le manager demandeur n'ont accès qu'aux offres auxquelles ils sont rattachés. **Séparations** : RG02, RG11 (SoD1).

## 2.8 Paramètres pressentis

| Code | Paramètre | Défaut |
|------|-----------|--------|
| P01 | Séquences demande / offre | `DR-{YYYY}-{SEQ:4}`, `OF-{YYYY}-{SEQ:4}` |
| P02 | Plafond de salaire sans approbation de direction (0 = toujours) | 0 |
| P03 | Offre sans demande autorisée | Non |
| P04 | Conservation des candidats inactifs (mois) | 24 |
| P05 | Avis du jury masqués avant sa propre évaluation | Oui |
| P06 | Pièces : types et taille max (Mo) | pdf, doc, docx, jpg, png ; 5 |
| P07 | Informer le manager d'un candidat interne à l'étape entretien | Oui |
| P08 | Accepter les candidatures après la date limite (chargé seulement) | Oui |
| P09 | Alerte candidature sans mouvement (jours) | 10 |
| P10 | Message obligatoire à la clôture | Oui |
| P11 | Inclure les évaluations dans l'export candidat | Non |
| P12 | Notifier les salariés des offres internes | Non |
| P13 | Délai de réponse par défaut d'une proposition (jours) | 7 |
