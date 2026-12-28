---
name: "omni-module-builder"
description: "Conçoit et code un module Omni complet et poussé (Django/DRF + Next.js) : référentiel métier, sous-domaines, fonctionnalités, configuration, diagrammes, modèles, API, interface, tests, docs."
---

# Omni Module Builder

Construit un module Omni de bout en bout : du besoin métier jusqu'au code testé, en passant par un **référentiel métier** (normes, sous-domaines), une **spécification fonctionnelle détaillée** et une **spécification complète de la configuration**. Il s'applique aussi à un add-on (même pipeline, périmètre réduit).

**Niveau d'exigence visé** : celui des logiciels de référence de l'auteur, **Shelve** (gestion d'archives physiques et numériques : 160+ modèles, profils de métadonnées, ISAD(G), EAD, SEDA, SKOS, magasins, versements, communications, chariots) et **ChurchWave** (40 modules Django multi-tenant : valeurs par défaut idempotentes, garde-fous de suppression, matrice d'accès, navigation déclarative, tests de cloisonnement). Un module Omni n'est jamais une liste de 3 ou 4 écrans CRUD : c'est un **domaine métier complet**.

Stack : Django 5 + Django REST Framework, PostgreSQL, Celery/Redis, Next.js (TypeScript), Docker. **Pas d'application mobile native** : interface web responsive uniquement.

Langue : documents et interface en français par défaut, code et identifiants en anglais, textes visibles traduisibles (gettext côté Django, i18next côté Next.js).

---

## Règles absolues

1. On ne passe jamais à l'étape suivante sans validation explicite de l'utilisateur. Il peut demander de valider plusieurs étapes d'un coup.
2. Le code n'est écrit qu'après validation des fonctionnalités, de la configuration, des diagrammes et du modèle de données.
3. **Rien de sommaire** : chaque fonctionnalité est décrite jusqu'à ses règles de gestion, ses écrans, ses notifications, ses paramètres et ses critères d'acceptation. Une ligne du type « gérer les courriers » n'est jamais acceptée comme spécification.
4. Tout comportement qui peut varier d'un client, d'une entité ou d'un pays à l'autre devient un **paramètre**, une **liste de valeurs** ou un **modèle**, jamais une valeur en dur.
5. Chaque élément porte un identifiant stable, réutilisé jusqu'aux tests : `F01` (fonctionnalité), `RG01` (règle de gestion), `P01` (paramètre), `C01` (contrôle de configuration), `A01` (activité), `N01` (notification), `R01` (rapport).
6. Chaque étape produit un livrable versionné dans `omni_<module>/docs/`.
7. **Profondeur métier obligatoire** : le module couvre tout le cycle de vie de son domaine (référentiels, entrée, vie, mouvements, sortie, conformité, interopérabilité, publication, pilotage). Le test de profondeur de l'étape 1b doit passer avant l'étape 2.
8. **Normes d'abord** : quand un domaine a des normes professionnelles (archives, comptabilité, santé, bibliothèques…), chaque élément de la norme est rattaché à un champ, une fonction ou une exclusion justifiée.
9. **Patrons Omni** : appliquer les patrons de conception de l'annexe (type configurable, profils de métadonnées, emplacements, mouvements tracés, paniers, garde-fous…) partout où ils s'appliquent, au lieu de réinventer.

```
ÉTAPE 1  → CADRAGE
ÉTAPE 1b → RÉFÉRENTIEL MÉTIER, NORMES ET SOUS-DOMAINES
ÉTAPE 2  → SPÉCIFICATION FONCTIONNELLE DÉTAILLÉE
ÉTAPE 3  → SPÉCIFICATION DE LA CONFIGURATION
ÉTAPE 4  → DIAGRAMMES D'ACTIVITÉS
ÉTAPE 5  → DIAGRAMMES D'ÉTATS
ÉTAPE 6  → DIAGRAMME DE CLASSES ET DICTIONNAIRE DE DONNÉES
ÉTAPE 7  → MANIFESTE
ÉTAPE 8  → BACKEND
ÉTAPE 9  → INTERFACE WEB
ÉTAPE 10 → TESTS (écrits avec 8 et 9)
ÉTAPE 11 → DOCUMENTATION ET CONTRÔLE QUALITÉ
```

---

## ÉTAPE 1 — Cadrage

Recueillir (au plus 3 questions par échange, inférer le reste et l'annoncer) :

| # | Information | Exemple |
|---|-------------|---------|
| 1 | Numéro et nom du module dans le catalogue Omni | 116 Correspondances |
| 2 | Type : module transversal, vertical ou add-on (et module parent) | Module transversal |
| 3 | Problème résolu et objectifs mesurables | Aucun courrier perdu, délai de traitement suivi |
| 4 | Utilisateurs : postes, groupes, externes (portail) | Secrétariat, chef du courrier, directeur, expéditeur externe |
| 5 | Modules requis, et requis **configurés** | 9 Contacts ; add-on Documents numériques → 14 Archivage configuré |
| 6 | Add-ons obligatoires, facultatifs, conditionnels | Registre chronologique obligatoire |
| 7 | Contraintes pays, légales ou sectorielles | Pack pays, données personnelles, valeur probante |
| 8 | Périmètre MVP et hors périmètre | Entrant et sortant ; parapheur hors MVP |
| 9 | Volumes attendus | 50 à 500 courriers par jour et par entité |

**Règle des dépendances légères** : le module ne requiert que ce sans quoi il ne fonctionne pas. Tout le reste devient un add-on. Profondeur maximale : 3 niveaux, noyau (modules 1–7) non compris.

Livrable : `01-cadrage.md` (récapitulatif, hypothèses, points ouverts).

---

## ÉTAPE 1b — Référentiel métier, normes et sous-domaines

Cette étape empêche un module sommaire. Elle produit la carte complète du domaine **avant** de détailler les fonctionnalités.

### 1b.1 Normes et référentiels professionnels

Lister les normes, lois et formats du domaine, puis une **matrice de conformité** :

| Norme / format | Élément | Couverture dans le module | Champ, fonction ou exclusion justifiée |
|----------------|---------|---------------------------|----------------------------------------|
| ISAD(G) | 3.1.1 Référence | Oui | `Record.code` |
| ISAD(G) | 3.3.2 Tri, éliminations, sort final | Oui | `Record.appraisal` + module Sort final |

Exemples de normes par domaine : archives (ISAD(G), ISAAR(CPF), ISO 15489, EAD, SEDA, Dublin Core, ISO 25964/SKOS), comptabilité (SYSCOHADA, IFRS), santé (HL7/FHIR, CIM), bibliothèques (MARC 21/UNIMARC, RDA, Z39.50), facturation électronique (Peppol, formats nationaux). Ne citer une norme que si elle existe ; la vérifier en cas de doute.

### 1b.2 Logiciels de référence

Comparer avec au moins deux logiciels du marché ou de l'auteur (pour les archives : Shelve, AtoM ; pour les églises : ChurchWave). Tableau : fonctionnalité → présente chez eux → retenue / écartée / améliorée.

### 1b.3 Glossaire métier

Chaque terme du domaine avec sa définition et son nom technique (ex. *bordereau de versement* → `TransferSlip`, *cotation* → `Imputation`, *sort final* → `FinalDisposition`). Le glossaire fixe les noms des classes.

### 1b.4 Découpage en sous-domaines

Passer la **liste de profondeur** : pour chaque ligne, dire quels sous-domaines la couvrent.

| # | Dimension | Question |
|---|-----------|----------|
| D01 | Référentiels | Quels plans, typologies, nomenclatures, listes et règles structurent le domaine ? |
| D02 | Types configurables | Quels objets ont des types qui portent un comportement (préfixe, droits, métadonnées, durées) ? |
| D03 | Métadonnées | Faut-il des profils de métadonnées par type, définis par l'administrateur ? |
| D04 | Entrée | Comment les objets entrent-ils (création, import, versement, réception, acquisition) ? |
| D05 | Vie | Modification, versions, validation, signature, indexation |
| D06 | Physique | Y a-t-il des objets physiques, des emplacements, des contenants, des étiquettes ou codes-barres ? |
| D07 | Numérique | Fichiers, versions, aperçus, extraction de texte, stockage protégé |
| D08 | Mouvements | Prêts, réservations, transferts, retours, relances, avec qui / quand |
| D09 | Opérations de masse | Paniers ou chariots de sélection, actions groupées |
| D10 | Sortie | Clôture, élimination, sort final, transfert définitif, archivage |
| D11 | Conformité | Lois, délais légaux, communicabilité, conservation, données personnelles |
| D12 | Organisation | Cloisonnement, délégations, intérims, rattachement des lieux aux organisations |
| D13 | Collaboration | Espaces de travail, commentaires, tâches, circuits de validation |
| D14 | Interopérabilité | Formats normalisés d'export et d'import, API, synchronisation externe |
| D15 | Publication | Portail public, catalogue en ligne, demandes externes |
| D16 | Recherche et IA | Recherche plein texte, sémantique, thésaurus, résumé, indexation automatique |
| D17 | Pilotage | Statistiques, tableaux de bord, rapports réglementaires |
| D18 | Exploitation | Sauvegardes, journaux, valeurs par défaut, mises à jour, quotas |

### 1b.5 Carte des sous-domaines

Pour chaque sous-domaine (`SD01`…) : objectif, objets (classes pressenties), fonctions principales, référentiels, liens avec les autres sous-domaines et modules.

### 1b.6 Test de profondeur (bloquant)

- [ ] Chaque dimension D01–D18 est couverte ou explicitement exclue avec une raison.
- [ ] Chaque sous-domaine a : au moins un référentiel ou paramètre, un cycle de vie complet (entrée → vie → sortie), un rapport, un import ou export.
- [ ] La matrice de conformité ne laisse aucun élément de norme sans décision.
- [ ] La comparaison avec les logiciels de référence ne révèle aucun manque non justifié.
- [ ] Ordre de grandeur cohérent : un module de niveau ERP compte souvent **20 à 60 classes**. En dessous de 10, justifier pourquoi le domaine est petit.

### 1b.7 Exemple du niveau attendu : module Archivage / GED (14)

Inspiré de Shelve et du module Archives de ChurchWave. Un module Archivage qui ne contient pas l'essentiel de ce qui suit est **refusé comme sommaire**.

| SD | Sous-domaine | Objets principaux | Fonctions et règles clés |
|----|--------------|-------------------|--------------------------|
| SD01 | Plan de classement | Activité (hiérarchique, code, parent), lien activité ↔ organisations | Arborescence illimitée, communicabilité et règle de conservation héritées par activité, plan par défaut livré |
| SD02 | Calendrier de conservation | Règle de conservation (code, durée, sort final), sort final (conserver, détruire, trier), loi et article de loi | Durée calculée à partir d'une date de départ, référence légale obligatoire, conservation définitive possible |
| SD03 | Communicabilité | Délai de communicabilité (code, durée), niveau de confidentialité | Date de libre communication calculée, blocage de la communication avant terme sauf dérogation tracée |
| SD04 | Description (ISAD(G)) | Notice (26 éléments ISAD(G) : identification, contexte, contenu, accès, sources complémentaires, notes, contrôle), niveau de description (fonds, série, dossier, pièce), support, statut, langue, lien entre notices, notices périodiques | Hiérarchie parent-enfant, dates exactes ou intervalles et format de date, importance matérielle, héritage des champs du parent |
| SD05 | Producteurs et auteurs | Producteur (type, notice ISAAR(CPF)), contact | Un producteur par notice ou plusieurs, historique biographique |
| SD06 | Indexation et thésaurus | Schéma, concept, libellé (préféré, alternatif), relation (générique, spécifique, associé), note, collection, import RDF/SKOS ; mots-clés libres | Indexation des notices, dossiers et documents ; recherche par concept et ses relations |
| SD07 | Types numériques configurables | Type de dossier, type de document : préfixe et gabarit de code, niveau d'accès par défaut, types MIME et extensions autorisés, taille max, signature et approbation requises, métadonnées obligatoires, durée de conservation, versionnage et nombre max de versions, icône, couleur, types de documents autorisés par type de dossier | Le type pilote le comportement ; types système non supprimables |
| SD08 | Profils de métadonnées | Définition de métadonnée (code, type de donnée, règles de validation, options, liste de référence, recherchable), modèle de métadonnées, profil par type (obligatoire, visible, lecture seule, valeur par défaut, validation, ordre), liste et valeur de référence | Validation dynamique des métadonnées selon le profil du type ; recherche sur les champs recherchables |
| SD09 | Archives numériques | Dossier (hiérarchique, compteurs de documents, sous-dossiers et taille, dates extrêmes, statut, approbation), document (versions, version courante, check-out / check-in, signature avec empreinte et révocation motivée, approbation, niveau d'accès, date de fin de conservation, compteurs de vues et téléchargements) | Restauration d'une version, verrou d'édition, extraction de texte, vignettes, fichiers servis par URL signée |
| SD10 | Magasins et emplacements physiques | Bâtiment (adresse, capacité), étage, salle (type, visibilité, organisations rattachées), rayonnage (face, travée, tablette, longueur), contenant (code, statut, propriétés de format : largeur, longueur, profondeur ; position x, y, z) | Lien notices ↔ contenants, métrage linéaire et taux d'occupation, codes-barres et étiquettes |
| SD11 | Copies et supports | Copie d'une archive : numérique ou physique, original ou copie, support, état de conservation, emplacement, synchronisation externe (ex. Drive) | Plusieurs copies par archive, prêt et transfert par copie |
| SD12 | Entrées | Accroissement (statut, dates de création et d'autorisation), bordereau de versement (émetteur et archiviste avec leurs organisations, statut, reçu / approuvé / intégré avec qui et quand), lignes du bordereau avec contenants, mots-clés et pièces jointes, dépôts | Circuit réception → contrôle → approbation → intégration ; intégration qui crée les notices |
| SD13 | Transferts | Transfert numérique → physique (validation, association, suppression du numérique après transfert si paramétré), transfert entre emplacements | Métadonnées de transfert conservées, traçabilité complète |
| SD14 | Communication | Réservation, communication (opérateur et demandeur avec leurs organisations, date de retour prévue et effective, statut énuméré), réservation convertie en communication | Contrôle de communicabilité, relances de retard, historique par notice |
| SD15 | Sort final et éliminations | Proposition d'élimination, visa, bordereau d'élimination | Échéances calculées par SD02, aucune destruction sans visa tracé |
| SD16 | Chariots (opérations de masse) | Chariot typé (public ou privé, organisation propriétaire) contenant notices, contenants, salles, rayonnages, bâtiments, courriers, communications, bordereaux, documents numériques | Actions groupées : déplacer, changer de statut, imprimer étiquettes, exporter, communiquer |
| SD17 | Interopérabilité | Exports et imports EAD, SEDA (paquet zip), Dublin Core, RDF/SKOS | Aller-retour sans perte sur un jeu de test |
| SD18 | Portail public (OPAC) | Notice publiée, demande de document, réservation publique, utilisateur public, page, actualité, événement, retour d'usager, journal des recherches | Publication contrôlée par la communicabilité, file de traitement des demandes |
| SD19 | Espaces de travail et circuits | Espace collaboratif (membres, invitations, dossiers, quotas de stockage), définition de circuit (BPMN, versions), instance, transition | Validation des documents et bordereaux par circuit |
| SD20 | IA | Recherche sémantique, résumé, indexation suggérée, invites (prompts) et journal d'usage | Suggestions jamais appliquées sans validation humaine |
| SD21 | Exploitation | Planification des sauvegardes, journaux, paramètres par catégorie, plan et règles par défaut, règles de référence configurables | Valeurs par défaut idempotentes, archiver avant de supprimer |

Livrable : `01b-referentiel.md` (normes et matrice de conformité, comparaison, glossaire, liste de profondeur, carte des sous-domaines, test de profondeur).

---

## ÉTAPE 2 — Spécification fonctionnelle détaillée

C'est l'étape centrale. Elle se fait en sept passes.

### 2.1 Arbre des fonctionnalités

Découper le module en fonctionnalités (`F01`…), puis en sous-fonctionnalités (`F01.1`…). Chaque fonctionnalité a une priorité **MoSCoW** (Doit / Devrait / Pourrait / Ne fera pas) et une cible (MVP, version suivante, add-on).

### 2.2 Grille des fonctionnalités standard

Pour **chaque objet métier** du module, passer la grille ci-dessous. Chaque ligne reçoit une décision : `Oui` (avec détail), `Non` (avec raison), `Add-on` (lequel), `Paramétrable` (quel paramètre). Aucune ligne ne reste vide.

| # | Fonctionnalité standard | À préciser |
|---|-------------------------|------------|
| S01 | Création | Champs obligatoires, valeurs par défaut, création rapide depuis un autre écran |
| S02 | Modification | Champs verrouillés selon l'état, qui peut modifier quoi |
| S03 | Duplication | Champs copiés ou réinitialisés |
| S04 | Archivage / désarchivage | Objets archivés exclus des listes par défaut |
| S05 | Suppression | Logique (corbeille) ou interdite après usage ; délai de purge |
| S06 | Numérotation | Séquence, format, remise à zéro, sans trou si légal (voir 3.3) |
| S07 | Vues de liste | Colonnes, tri, regroupement, filtres, vue Kanban ou calendrier si utile |
| S08 | Vues enregistrées | Personnelles et partagées, vue par défaut par poste |
| S09 | Recherche | Champs recherchés, recherche globale (module 122) |
| S10 | Actions groupées | Lesquelles, limites, confirmation |
| S11 | Import | Modèle Excel/CSV fourni, correspondance des colonnes, rapport d'erreurs, simulation avant import |
| S12 | Export | Excel, CSV, PDF ; respect des droits et des champs masqués |
| S13 | Pièces jointes | Stockage dans Archivage (14) si installé, sinon stockage simple ; types et taille max |
| S14 | Discussion | Commentaires, mentions @, abonnés |
| S15 | Historique | Journal des modifications champ par champ (module 6) |
| S16 | Activités et rappels | Tâches liées (module 12), échéances |
| S17 | Notifications | Voir matrice 2.5 |
| S18 | Impression | Modèles PDF (module 121), mentions légales |
| S19 | Étiquettes et catégories | Listes de valeurs (3.2) |
| S20 | Champs personnalisés | Extension par Omni Studio (81) |
| S21 | Validation / approbation | Circuit via Workflows (16) si installé |
| S22 | Multi-entité | Cloisonnement, partage, transfert entre entités |
| S23 | Multi-devise / multilingue | Montants, contenus traduisibles |
| S24 | Portail externe | Ce que voit un client, membre ou fournisseur |
| S25 | Rapports et tableaux de bord | Voir 2.6 |
| S26 | Tâches planifiées | Relances, clôtures, calculs nocturnes |
| S27 | API et webhooks | Endpoints, événements exposés |
| S28 | Outils MCP | Lecture, écriture, actions sensibles |
| S29 | Données personnelles | Durée de conservation, anonymisation, export pour une demande d'accès (module 125) |
| S30 | Hors-ligne | Seulement si l'usage l'exige (caisse, terrain) |
| S31 | Accessibilité | Clavier, lecteurs d'écran |
| S32 | Type configurable | L'objet a-t-il un type qui porte préfixe, gabarit de code, droits, métadonnées, durées ? (patron T1) |
| S33 | Profil de métadonnées | Métadonnées définies par l'administrateur selon le type (patron T2) |
| S34 | Emplacement physique | Bâtiment → salle → rayonnage → contenant, position, code-barres (patron T3) |
| S35 | Mouvements tracés | Prêt, réservation, transfert, retour : qui, quand, de quelle organisation (patron T4) |
| S36 | Panier / chariot | Ajout à un panier pour actions groupées (patron T5) |
| S37 | Garde-fou de suppression | Archiver avant de supprimer, suppression bloquée si utilisé (patron T6) |
| S38 | Versions et verrou | Versions, restauration, check-out / check-in (patron T7) |
| S39 | Signature | Empreinte, signataire, date, révocation motivée (patron T8) |
| S40 | Interopérabilité | Formats normalisés du domaine en export et import (patron T9) |
| S41 | Indexation | Mots-clés, thésaurus, sujets |
| S42 | Quotas | Limites du forfait Omni Cloud (nombre, stockage), message clair au dépassement |

### 2.3 Fiche détaillée par fonctionnalité

Chaque fonctionnalité `Doit` ou `Devrait` a une fiche complète :

```markdown
### F03 — Imputer un courrier entrant

**Objectif** : attribuer le courrier à l'unité qui doit le traiter.
**Acteurs** : chef du courrier (exécute), directeur (peut réimputer).
**Priorité** : Doit — MVP.
**Déclencheur** : courrier à l'état « Enregistré ».
**Préconditions** : au moins une unité active dans l'entité.

**Déroulement nominal**
1. L'utilisateur ouvre la fiche du courrier.
2. Il choisit l'unité destinataire (liste filtrée sur l'entité), et en option un agent.
3. Il ajoute une instruction (texte libre, 1 000 caractères max).
4. Il valide ; le courrier passe à « Imputé ».

**Variantes et exceptions**
- 4a. Imputation multiple (P07 = oui) : une unité principale et des unités en copie.
- 4b. Unité inactive → refus avec message.
- 4c. Délai de traitement calculé selon P05 et le type de courrier.

**Règles de gestion** : RG04, RG05, RG06.
**Données** : Mail.unit, Mail.assignee, Mail.instruction, Mail.due_date.
**Écrans** : fiche courrier (action « Imputer »), boîte « À imputer ».
**Notifications** : N02 (unité imputée), N03 (agent désigné).
**Paramètres** : P05, P07.
**Événement** : mail.imputed.
**Droits** : correspondence.impute ; réimputation : correspondence.reimpute.

**Critères d'acceptation**
- Étant donné un courrier « Enregistré », quand le chef du courrier l'impute à une unité active, alors son état devient « Imputé » et l'unité reçoit N02.
- Étant donné une unité inactive, quand on tente de l'imputer, alors l'action est refusée avec le message « Unité inactive ».
```

Critères d'acceptation au format **Étant donné / Quand / Alors** : ils deviennent directement des tests (étape 10).

### 2.4 Catalogue des règles de gestion

| Code | Règle | Formule ou condition | Paramètre lié | Fonctionnalités |
|------|-------|----------------------|---------------|-----------------|
| RG04 | Date d'échéance | date d'enregistrement + délai du type de courrier (jours ouvrés selon le calendrier de l'entité) | P05 | F03 |
| RG05 | Pas d'imputation d'un courrier clos | état ≠ Clos | — | F03 |

Toute règle chiffrée ou variable pointe vers un paramètre.

### 2.5 Matrice des notifications

| Code | Événement | Destinataires | Canaux | Modèle | Désactivable par | Délai / répétition |
|------|-----------|---------------|--------|--------|------------------|--------------------|
| N02 | mail.imputed | Responsable de l'unité | In-app, email | `mail_imputed` | Administrateur du module | Immédiat |
| N05 | Échéance dépassée | Agent, responsable | In-app, email, SMS (si add-on) | `mail_overdue` | Administrateur | Quotidien jusqu'à clôture |

### 2.6 Rapports et indicateurs

| Code | Rapport / indicateur | Mesure | Filtres | Regroupements | Export | Droits |
|------|----------------------|--------|---------|---------------|--------|--------|
| R01 | Courriers en retard | Nombre, ancienneté moyenne | Entité, unité, type, période | Unité, type | Excel, PDF | correspondence.report |

Pour chaque indicateur de tableau de bord : définition exacte, formule, fréquence de rafraîchissement.

### 2.7 Matrice des droits par défaut

| Action | Secrétariat | Chef du courrier | Directeur | Administrateur du module | Externe (portail) |
|--------|-------------|------------------|-----------|--------------------------|-------------------|
| Enregistrer | ✓ | ✓ | — | ✓ | — |
| Imputer | — | ✓ | ✓ | ✓ | — |
| Supprimer | — | — | — | ✓ (corbeille) | — |

Indiquer le périmètre par défaut (ses enregistrements, son unité, son entité) et les interdictions explicites ou séparations des tâches.

Livrable : `02-fonctionnalites.md` (arbre, grille standard, fiches, règles, notifications, rapports, droits). Le présenter par blocs si le module est gros.

---

## ÉTAPE 3 — Spécification de la configuration

Décrit **tout ce que l'administrateur peut régler**, où, par qui, et ce qui doit être réglé avant usage.

### 3.1 Paramètres du module

| Code | Clé | Libellé | Type | Défaut | Portée | Modifiable par | Validation | Effet | Verrouillé après usage | Dépend de |
|------|-----|---------|------|--------|--------|----------------|------------|-------|------------------------|-----------|
| P01 | `numbering.incoming_pattern` | Format du n° des courriers entrants | Gabarit | `CE-{ENTITY}-{YYYY}-{SEQ:5}` | Entité | Administrateur du module | Doit contenir `{SEQ}` | Numérotation | Oui (après le 1er courrier de l'année) | — |
| P05 | `deadline.default_days` | Délai de traitement par défaut | Entier | 15 | Organisation, entité ; surchargé par type | Administrateur du module | 1 à 365 | RG04 | Non | — |
| P07 | `imputation.allow_multiple` | Imputation à plusieurs unités | Booléen | Non | Organisation | Administrateur | — | F03 4a | Non | — |
| P12 | `digital.require_scan` | Scan obligatoire à l'enregistrement | Booléen | Non | Entité | Administrateur | — | F01 | Non | Add-on Documents numériques |

**Types autorisés** : booléen, entier, décimal, texte, texte multilingue, choix unique, choix multiple, durée, date, heure, gabarit, référence (vers un objet Omni), JSON validé par schéma.

**Portées et résolution** : utilisateur → unité → entité → organisation → valeur par défaut du module. La valeur la plus proche l'emporte, sauf si un paramètre est marqué **imposé** à un niveau supérieur.

**Organisation des paramètres** en sections affichées dans l'écran de configuration : Général, Numérotation, Délais, Notifications, Impression, Intégrations, Add-ons.

### 3.2 Données de référence (listes de valeurs)

| Liste | Valeurs livrées par défaut | Champs | Modifiable par | Règles |
|-------|----------------------------|--------|----------------|--------|
| Types de courrier | Demande, réclamation, invitation, facture, note officielle | Code, libellé multilingue, délai (surcharge P05), couleur, actif | Administrateur du module | Archivable, non supprimable si utilisée |
| Niveaux de confidentialité | Normal, confidentiel, secret | Code, libellé, droits supplémentaires requis | Administrateur | Ordre figé |
| Modes de réception | Main propre, poste, email, portail | Code, libellé | Administrateur | — |

Les valeurs par défaut sont livrées par une **migration de données** et traduites selon la locale de l'entité. Les packs pays peuvent en ajouter.

### 3.3 Séquences de numérotation

| Séquence | Gabarit par défaut | Jetons disponibles | Remise à zéro | Portée | Sans trou |
|----------|--------------------|--------------------|---------------|--------|-----------|
| Courrier entrant | `CE-{ENTITY}-{YYYY}-{SEQ:5}` | `{ENTITY}`, `{UNIT}`, `{YYYY}`, `{YY}`, `{MM}`, `{SEQ:n}`, `{TYPE}` | Annuelle | Entité | Oui |

Afficher un **aperçu** du prochain numéro dans l'écran de configuration.

### 3.4 Modèles de documents et de messages

| Modèle | Usage | Format | Variables disponibles | Modifiable par |
|--------|-------|--------|-----------------------|----------------|
| `mail_receipt` | Accusé de réception | PDF (module 121) | `{{ mail.number }}`, `{{ mail.subject }}`, `{{ sender.name }}`, `{{ entity.name }}`, `{{ date }}` | Administrateur |
| `mail_imputed` | Notification N02 | Email, in-app | `{{ mail.number }}`, `{{ unit.name }}`, `{{ due_date }}`, `{{ link }}` | Administrateur |

### 3.5 Éléments livrés comme modèles

- **Modèles de postes** avec leurs droits par défaut (matrice 2.7).
- **Circuits de validation par défaut** (si Workflows est installé).
- **Tableaux de bord par défaut** par poste.
- **Vues de liste par défaut** par poste.
- **Données de démonstration** réalistes pour le bac à sable.

### 3.6 Liste de contrôle « module configuré »

C'est ce que vérifient le registre et les add-ons qui requièrent ce module **configuré**.

| # | Contrôle | Vérification automatique | Bloquant | Message si absent |
|---|----------|--------------------------|----------|-------------------|
| C01 | Au moins une unité active pouvant recevoir du courrier | `Unit.objects.active().exists()` | Oui | « Créez au moins une unité destinataire. » |
| C02 | Gabarits de numérotation valides | Validation de P01, P02 | Oui | « Le format du numéro doit contenir {SEQ}. » |
| C03 | Modèle d'accusé de réception relu | Indicateur posé par l'administrateur | Non | « Vérifiez le modèle d'accusé de réception. » |

### 3.7 Assistant de configuration

Étapes guidées proposées à la première activation : 1) contrôles bloquants, 2) paramètres essentiels (valeurs par défaut pré-remplies), 3) listes de valeurs, 4) postes et droits, 5) modèles, 6) récapitulatif et activation. L'assistant peut être repris plus tard et ne perd rien.

### 3.8 Configuration liée aux add-ons et aux packs pays

Pour chaque add-on : paramètres qu'il ajoute, contrôles de configuration supplémentaires, ce qui change dans les écrans. Pour chaque pack pays : paramètres imposés ou valeurs par défaut différentes.

### 3.9 Transport de la configuration

La configuration complète d'une entité s'exporte et s'importe en YAML (paramètres, listes, séquences, modèles, postes) pour la copier vers une autre entité, un autre client ou le bac à sable. Toute modification de paramètre est tracée (qui, quand, ancienne et nouvelle valeur).

### 3.10 Valeurs par défaut idempotentes

Chaque module livre un fichier `defaults.py` qui crée, à la création d'une entité ou à l'activation du module, ses référentiels de départ (ex. plan de classement, règles de conservation et leurs liens, types de documents, listes de valeurs). Règles :
- **Idempotent** : relancé, il ne crée rien en double (`get_or_create` sur le code).
- **Ne supprime et n'écrase jamais** une personnalisation du client ; il complète seulement les champs vides.
- Renvoie les compteurs des objets créés ; appelé par l'assistant, par la création d'entité et par une commande d'administration.
- Les valeurs dépendent du pack pays et de la langue de l'entité.

### 3.11 Navigation et accès au module

- **Navigation déclarative** : chaque écran est un nœud (module → onglet → sous-onglet, 3 niveaux max) avec un état : actif, inactif, caché, nouveau.
- **Matrice d'accès** par entité × poste × nœud : aucun, lecture, édition ; modifiable par l'administrateur, avec valeurs par défaut par poste.
- Le menu et les routes d'API sont filtrés par cette matrice, en plus des droits fins de l'étape 2.7.
- **Menu latéral** (mode activable, `docs/menu-lateral.md`) : classer les écrans du module pour ce menu dès le cadrage. Il comprend 5 boutons épinglés au plus, création incluse : la file du jour, la liste principale, ce qui attend une décision, puis un seul bouton « Nouveau … ». Viennent ensuite 1 à 4 catégories (les `group` des ressources), avec 7 boutons au plus chacune. « Statistiques » et « Configuration » sont toujours en pied. On n'épingle jamais un référentiel, un paramètre, un rapport, une sous-fiche ni un journal. Livrable : le tableau `Épinglés · Catégories · Pied` du module, ajouté au classement de `docs/menu-lateral.md`.

### 3.12 Règles de référence configurables

En plus des gabarits de séquence (3.3), proposer des règles prêtes à choisir (année-numéro, annéemoisjour-numéro, numéro séquentiel, aléatoire) et le gabarit par **type** d'objet (patron T1).

Livrable : `03-configuration.md`.

---

## ÉTAPE 4 — Diagrammes d'activités

Un diagramme **Mermaid** (`flowchart TD`) par processus métier, avec :

- un couloir par acteur (poste ou groupe) via des `subgraph` ;
- les décisions (losanges) et toutes leurs branches, y compris erreurs, annulations et délais dépassés ;
- les points de validation humaine ;
- les paramètres qui modifient le chemin, notés `⚙ P07` ;
- les événements émis, notés `⚡ mail.imputed` ;
- les appels aux autres modules, uniquement par événement ou interface publique.

```mermaid
flowchart TD
  subgraph Secrétariat
    A01[Recevoir le courrier] --> A02[Enregistrer : n° d'ordre, expéditeur, objet]
  end
  subgraph Chef du courrier
    A02 --> D1{Imputable ?}
    D1 -- Oui --> D2{⚙ P07 imputation multiple ?}
    D2 -- Non --> A03[Imputer à une unité]
    D2 -- Oui --> A03b[Imputer à une unité principale + copies]
    D1 -- Non --> A04[Classer sans suite]
  end
  A03 --> E1((⚡ mail.imputed))
  A03b --> E1
```

Livrable : `04-activites.md`, un diagramme par processus et le tableau des activités :

| Code | Activité | Acteur | Fonctionnalité | Règles | Paramètres | Entrées | Sorties | Événement |
|------|----------|--------|----------------|--------|------------|---------|---------|-----------|

---

## ÉTAPE 5 — Diagrammes d'états

Pour chaque objet qui a un cycle de vie, un `stateDiagram-v2` Mermaid.

- États en énumération fermée (`TextChoices`) ; transitions uniquement via les services.
- Chaque transition = **une fonction de service** + **une permission**.
- Champs modifiables par état (ex. objet verrouillé après « Clos »).
- Transitions automatiques (tâches planifiées) identifiées comme telles.
- Transitions interdites listées explicitement.

Livrable : `05-etats.md` :

| De | Vers | Déclencheur | Permission | Condition / règle | Paramètre | Événement | Automatique |
|----|------|-------------|------------|-------------------|-----------|-----------|-------------|

---

## ÉTAPE 6 — Diagramme de classes et dictionnaire de données

`classDiagram` Mermaid avec attributs typés, cardinalités et relations.

**Objets communs : on étend, on ne recrée jamais.**

| Besoin | Objet commun à référencer |
|--------|---------------------------|
| Personne ou organisation (client, patient, membre, expéditeur…) | `contacts.Party` (module 9) |
| Article ou service | `catalog.Product` (module 120) |
| Employé | `hr.Employee` (module 31) |
| Document ou fichier | `records.Document` (module 14) |
| Entité, unité, poste | `org.Entity`, `org.Unit`, `org.Position` (module 1) |
| Adresse | `core.Address` |

Si un objet commun est requis mais que son module n'est pas une dépendance, revoir l'étape 1 au lieu de dupliquer l'objet.

Inclure aussi les classes de **configuration** (listes de valeurs de 3.2) : ce sont des modèles à part entière.

Un diagramme par sous-domaine de l'étape 1b, plus un diagramme d'ensemble des relations entre sous-domaines. Appliquer les patrons T1 à T12 de l'annexe et indiquer dans le dictionnaire quel patron chaque classe suit. Pour un module de niveau ERP, attendre 20 à 60 classes : un résultat à 5 classes signale un découpage incomplet.

Livrable : `06-classes.md` avec le diagramme et le dictionnaire :

| Classe | Champ | Type | Obligatoire | Défaut | Contraintes | Sensible | Traduisible | Modifiable selon l'état | Description |
|--------|-------|------|-------------|--------|-------------|----------|-------------|-------------------------|-------------|

Marquer **sensible** tout champ personnel, médical, financier ou salarial : il sera masquable par les droits.

---

## ÉTAPE 7 — Manifeste

Fichier `omni_manifest.yaml` à la racine du module, lu par le registre (module 3).

```yaml
module: correspondence
number: 116
name: Correspondances
version: 0.1.0            # SemVer
edition: community
license: LGPL-3.0
requires:
  modules: [contacts]
  configured: []           # ex. records: [classification_plan, retention_rules]
  addons: []
  packs: []
addons:
  mandatory: [chrono_register]
  optional: [imputation_workflow, digital_documents, processing_tasks]
  conditional:
    - addon: imputation_workflow
      becomes_mandatory_when: { units_count_gte: 2 }
      grace_period_days: 30
incompatible_with: []
settings:
  - key: numbering.incoming_pattern
    code: P01
    type: template
    default: "CE-{ENTITY}-{YYYY}-{SEQ:5}"
    scope: [entity]
    editable_by: correspondence.admin
    lock_after_use: true
    section: numbering
  - key: deadline.default_days
    code: P05
    type: integer
    default: 15
    min: 1
    max: 365
    scope: [organisation, entity]
    editable_by: correspondence.admin
    section: deadlines
reference_data: [MailType, ConfidentialityLevel, ReceptionMode]
sequences:
  - { name: incoming_mail, setting: numbering.incoming_pattern, reset: yearly, gapless: true }
templates: [mail_receipt, mail_imputed, mail_overdue]
configuration_checks: [C01, C02, C03]
default_positions: [secretary, mail_officer, director, module_admin]
permissions:
  objects:
    Mail:
      actions: [view, create, change, impute, reimpute, close, delete, export, report]
      sensitive_fields: []
  separation_of_duties: []
notifications: [N02, N03, N05]
scheduled_tasks:
  - { name: send_overdue_reminders, schedule: "0 7 * * *" }
events:
  emits: [mail.registered, mail.imputed, mail.closed]
  consumes: [org.unit_deactivated]
mcp_tools:                 # pour l'add-on MCP du module
  - { name: list_pending_mail, access: read }
  - { name: register_mail, access: write }
migrations: true
```

Vérifier avant validation : chaque paramètre de l'étape 3 est déclaré ; chaque transition de l'étape 5 a une action dans `permissions` ; chaque événement des étapes 4 et 5 est dans `events.emits` ; chaque contrôle de configuration existe ; aucune dépendance superflue.

---

## ÉTAPE 8 — Backend Django/DRF

### Arborescence

```
omni_<module>/
├── omni_manifest.yaml
├── apps.py
├── models/              # un fichier par agrégat, + reference.py pour les listes de valeurs
├── services/            # logique métier : une fonction par activité ou transition
├── selectors/           # lectures et requêtes complexes
├── settings_schema.py   # schéma typé des paramètres (vérifié contre le manifeste)
├── configuration.py     # contrôles C01…, données de l'assistant
├── sequences.py
├── references.py        # règles de référence configurables (3.12)
├── defaults.py          # valeurs par défaut idempotentes (3.10)
├── guards.py            # garde-fous : archiver avant de supprimer, suppression si non utilisé
├── metadata.py          # validation dynamique des profils de métadonnées (patron T2)
├── interop/             # exports et imports normalisés (EAD, SEDA, Dublin Core…)
├── storage.py           # fichiers protégés, URL signées, vignettes, extraction de texte
├── reports.py           # R01…
├── notifications.py     # N01… : événement → destinataires → modèle
├── importers.py
├── exporters.py
├── api/
│   ├── serializers.py
│   ├── views.py         # ViewSets minces : ils appellent services et selectors
│   └── urls.py
├── permissions.py       # branché sur le moteur de droits Omni
├── events.py            # définition et émission des événements
├── handlers.py          # réactions aux événements consommés
├── tasks.py             # tâches Celery
├── fixtures/demo/       # données de démonstration
├── migrations/          # dont migrations de données pour les listes par défaut
├── templates/           # modèles PDF et messages par défaut
├── locale/
└── tests/
```

### Modèles

- Hériter de `OmniModel` : clé primaire UUID, `entity` pour le cloisonnement, `created_at`, `updated_at`, `created_by`, `updated_by`.
- Listes de valeurs : hériter de `OmniReferenceModel` (code, libellé multilingue, ordre, actif) ; suppression interdite si utilisée.
- Montants : `DecimalField` + devise ISO 4217. Jamais de `float` pour l'argent.
- Contraintes en base (`UniqueConstraint`, `CheckConstraint`) en plus des validations Python ; index sur les champs filtrés ou triés fréquemment.
- Cloisonnement par entité garanti aussi par Row-Level Security PostgreSQL.
- `verbose_name` traduisibles (`gettext_lazy`).

### Paramètres

Ne jamais lire un paramètre directement en base. Utiliser l'accès typé du noyau :

```python
from omni.core.settings import get_setting

days: int = get_setting("correspondence", "deadline.default_days", entity=mail.entity)
```

`get_setting` résout la cascade utilisateur → unité → entité → organisation → défaut, applique les valeurs imposées, valide le type et met en cache (invalidation à chaque modification). L'écriture passe par `set_setting(..., actor=...)`, qui vérifie le droit, le verrouillage après usage et trace le changement.

### Contrôles de configuration

```python
@configuration_check(code="C01", blocking=True,
                     message=_("Créez au moins une unité destinataire."))
def has_active_unit(entity: Entity) -> bool:
    return Unit.objects.for_entity(entity).active().exists()
```

Exposés par `GET /api/v1/<module>/configuration/status/`, utilisés par l'assistant et par le registre.

### Séquences

Numéro attribué dans la même transaction que l'enregistrement, avec verrou de ligne (`select_for_update`), pour garantir l'absence de trou et de doublon en cas d'accès simultanés.

### Garde-fous

- **Archiver avant de supprimer** pour les objets qui le déclarent : refus au niveau application (quel que soit le chemin : API, admin, script, `queryset.delete()`) **et** au niveau base (déclencheur), sauf suppression en cascade depuis un parent autorisé.
- Référentiels utilisés : archivage seulement, jamais suppression.
- Suppression logique (`SoftDeleteModel`) pour les objets métier, purge planifiée selon un paramètre.

### Profils de métadonnées

La validation construit dynamiquement les règles à partir du profil du type : obligatoire ou facultatif, type de donnée, options, liste de référence, règles supplémentaires, champ en lecture seule, valeur par défaut. Les métadonnées sont stockées en JSON validé et indexées pour les champs recherchables.

### Services

```python
@transaction.atomic
def impute_mail(*, mail: Mail, unit: Unit, actor: User,
                copies: list[Unit] | None = None, instruction: str = "") -> Mail:
    """F03 / A03 — Imputer un courrier. Règles : RG04, RG05, RG06, RG07."""
    ensure_permission(actor, "correspondence.impute", mail)
    if mail.status != Mail.Status.REGISTERED:
        raise InvalidTransition(mail.status, Mail.Status.IMPUTED)
    if not unit.is_active:
        raise BusinessRuleError("RG06", _("Unité inactive."))
    if copies and not get_setting("correspondence", "imputation.allow_multiple",
                                  entity=mail.entity):
        raise BusinessRuleError("RG07", _("Imputation multiple désactivée."))
    mail.unit, mail.instruction = unit, instruction
    mail.due_date = compute_due_date(mail)          # RG04, utilise P05
    mail.status = Mail.Status.IMPUTED
    mail.save(update_fields=["unit", "instruction", "due_date", "status", "updated_at"])
    transaction.on_commit(lambda: emit("mail.imputed", mail_id=mail.id, actor_id=actor.id))
    return mail
```

Règles :
- Arguments nommés uniquement, annotations de type partout.
- Docstring qui cite les codes `F`, `A` et `RG` : c'est la traçabilité.
- Une transaction par opération métier ; événements émis après le commit (`transaction.on_commit`).
- Erreurs métier par exceptions dédiées portant le code de règle, traduites en réponses API cohérentes.
- **Aucun import direct d'un autre module Omni** sauf ses interfaces publiques déclarées ; sinon passer par les événements.

### API

- REST versionnée (`/api/v1/<module>/`), schéma OpenAPI généré (drf-spectacular).
- Les vues ne contiennent pas de logique métier.
- Une action d'API par transition (`POST /mails/{id}/impute/`).
- Endpoints de configuration : paramètres (lecture/écriture par section), listes de valeurs, séquences (avec aperçu), modèles, statut de configuration, export/import YAML.
- Endpoints d'import avec mode **simulation** qui renvoie le rapport d'erreurs sans rien écrire.
- Pagination, filtres et tri standard Omni ; `select_related`/`prefetch_related` pour éviter les requêtes N+1.
- Droits vérifiés à chaque requête ; champs sensibles masqués selon les droits ; chaque réponse d'objet indique les actions autorisées à l'utilisateur.

### Sécurité (OWASP)

Validation de toutes les entrées, aucune requête SQL concaténée, fichiers vérifiés (type, taille, antivirus si disponible), secrets hors du code, journal d'audit (module 6) sur chaque action d'écriture, y compris les changements de configuration.

---

## ÉTAPE 9 — Interface web (Next.js)

- TypeScript strict ; client d'API généré depuis le schéma OpenAPI.
- Uniquement les composants du **design system Omni** et les pages types : **liste**, **fiche**, **formulaire**, **tableau de bord**.
- Responsive : utilisable au téléphone dans le navigateur. Hors-ligne seulement si le cadrage l'exige (caisse, terrain).
- Boutons d'action affichés selon les droits renvoyés par l'API (jamais la seule protection).
- Accessibilité WCAG 2.1 AA : libellés, contrastes, navigation au clavier, messages d'erreur explicites.
- Tous les textes passent par i18next ; formats de date, nombre et devise selon la locale.
- États de chargement, état vide, état d'erreur pour chaque écran.
- **Menu latéral natif.** Le menu se construit tout seul à partir des déclarations du backend ; aucun code d'interface n'est à écrire :
  - `group=` sur chaque `VResource` donne les catégories. Les listes de base (`VReference` ou groupe « Référentiels » / « Paramétrage ») vont dans « Configuration ». Les sous-fiches (`part_of`) n'y figurent pas, sauf `show_in_menu`.
  - À la fin de `urls.py`, ajouter `side_menu(M, "<liste 1>", "<liste 2>", "<liste 3>", create="<ressource>")` (`omni.vertical`). Cela fixe les boutons épinglés, dans l'ordre, et le bouton « Nouveau … » (il ouvre le formulaire de la liste avec `?new=1`). `side_menu` refuse plus de 5 entrées et les ressources inconnues. Les compteurs se déclarent seulement sur les files de travail épinglées : `counts={"<liste>": "status=submitted"}` (le filtre de la liste, dont le total s'affiche en rouge). `tests/test_side_menu.py` échoue si un module n'a pas de `side_menu()` ou épingle un référentiel.
  - Modules de base aux écrans écrits à la main : leur menu dans `frontend/src/lib/module-menus.ts`, avec l'accueil, la file du jour et la liste principale en premier, le bouton de création reconnu par `/new` ou `create: true`, puis « Configuration ».
  - Add-ons : jamais de bouton épinglé. Leurs écrans rejoignent un `group` du module hôte.

**Écrans de configuration obligatoires :**

| Écran | Contenu |
|-------|---------|
| Configuration du module | Paramètres par section, portée affichée (hérité / surchargé / imposé), aide pour chaque paramètre, bouton « revenir à la valeur héritée » |
| Listes de valeurs | Une page par liste : ajout, ordre, traduction, archivage |
| Numérotation | Gabarit, aperçu du prochain numéro, historique |
| Modèles | Éditeur avec liste des variables et aperçu |
| Postes et droits du module | Matrice postes × actions, périmètre |
| Assistant de configuration | Étapes de 3.7, progression, reprise |
| État de configuration | Contrôles C01… avec statut et lien vers la correction |

Livrable : tableau `écran → fonctionnalités → activités couvertes`.

---

## ÉTAPE 10 — Tests

Outils : pytest, pytest-django, factory_boy ; Playwright pour les parcours web essentiels.

| Type | Ce qui est vérifié |
|------|--------------------|
| Critères d'acceptation | Chaque « Étant donné / Quand / Alors » de l'étape 2 devient au moins un test |
| Règles de gestion | Chaque RG, cas limites compris |
| Services et transitions | Chaque activité et transition, cas nominal et cas d'erreur |
| Transitions interdites | Chaque transition listée comme interdite à l'étape 5 échoue |
| Paramètres | Valeur par défaut, cascade de portées, valeur imposée, verrouillage après usage, effet sur le comportement |
| Configuration | Chaque contrôle C (vrai et faux), assistant, export/import YAML aller-retour identique |
| Séquences | Format, remise à zéro, absence de trou et de doublon sous accès concurrents |
| Listes de valeurs | Valeurs par défaut installées, suppression refusée si utilisée |
| Notifications | Bons destinataires, bon canal, désactivation respectée |
| Rapports | Chiffres exacts sur un jeu de données connu, droits |
| Import / export | Simulation, rapport d'erreurs, respect des champs masqués |
| Droits | Autorisé, refusé, interdiction explicite, séparation des tâches, champs sensibles masqués |
| Cloisonnement | Un utilisateur d'une entité ne voit jamais les données d'une autre |
| Événements | Émis une seule fois, après commit, avec les bonnes données |
| API | Codes de retour, validation, pagination, absence de requêtes N+1 |
| Migrations | Application et retour arrière sur une base de test |
| Parcours web | Au moins un parcours complet par processus principal, plus l'assistant de configuration |
| Valeurs par défaut | `defaults.py` relancé deux fois ne crée aucun doublon et n'écrase aucune personnalisation |
| Garde-fous | Suppression refusée par l'API, l'admin, un queryset et en SQL direct ; cascade autorisée |
| Profils de métadonnées | Champ obligatoire manquant, mauvais type, valeur hors liste, champ en lecture seule modifié |
| Interopérabilité | Export puis import d'un jeu de test : données identiques ; fichier invalide rejeté avec rapport |
| Fichiers | URL signée expirée refusée, type ou taille non autorisé rejeté, vignette et texte extraits |
| Mouvements | Prêt refusé avant le délai de communicabilité, retour en retard détecté et relancé |
| Quotas | Dépassement du forfait bloqué avec message clair |
| Navigation et accès | Nœud caché ou accès « aucun » : absent du menu et route refusée ; cohérence matrice ↔ droits fins |

Couverture minimale : **90 % sur `services/`**, 80 % sur l'ensemble du module. Nommer les tests par code : `test_f03_rg06_refuse_unite_inactive`.

---

## ÉTAPE 11 — Documentation et contrôle qualité

### Documentation

- `README.md` : rôle, dépendances, installation, configuration requise.
- `docs/utilisateur.md` : un chapitre par fonctionnalité, en langage simple.
- `docs/administration.md` : **guide de configuration** complet (chaque paramètre, liste, séquence, modèle, poste ; ordre de configuration recommandé ; configurations types par taille d'organisation).
- `CHANGELOG.md` (SemVer) et notes de migration.
- Liste des événements, endpoints et outils MCP exposés.
- `docs/MODULE.md` : fiche d'architecture du module, **par sous-domaine** : modèles, fonctions, routes clés, tâches planifiées, intégrations.
- `docs/conformite.md` : matrice de conformité aux normes (étape 1b).
- `docs/recette/` : un **cahier de recette par sous-domaine** (scénarios numérotés, données de départ, actions, résultat attendu, case OK/KO), réutilisable par des testeurs non développeurs.
- `docs/manuel.md` et `docs/faq.md` : manuel utilisateur et questions fréquentes.
- Dossier `specs/<numéro>-<fonctionnalité>/` pour chaque évolution importante : `spec.md`, `research.md`, `data-model.md`, `contracts/`, `plan.md`, `tasks.md`, `quickstart.md`.

### Matrice de traçabilité (obligatoire)

| Fonctionnalité | Règles | Paramètres | Activités | Service | Endpoint | Écran | Tests |
|----------------|--------|------------|-----------|---------|----------|-------|-------|
| F03 | RG04–RG07 | P05, P07 | A03, A03b | `impute_mail` | `POST /mails/{id}/impute/` | Fiche courrier | `test_f03_*` |

Aucune fonctionnalité, règle ou paramètre sans test ; aucune activité sans service.

### Liste de contrôle finale

- [ ] Test de profondeur de l'étape 1b réussi ; matrice de conformité sans trou.
- [ ] Grille S01–S42 entièrement décidée pour chaque objet.
- [ ] Patrons T1–T12 appliqués là où ils s'appliquent.
- [ ] Valeurs par défaut idempotentes, garde-fous et cahiers de recette livrés.
- [ ] Chaque fonctionnalité Doit/Devrait a sa fiche complète et ses critères d'acceptation.
- [ ] Aucune valeur variable en dur : tout est paramètre, liste de valeurs ou modèle.
- [ ] Chaque paramètre a défaut, portée, validation, droit de modification et documentation.
- [ ] Liste de contrôle « configuré » implémentée et exposée.
- [ ] Ruff + Black + mypy sans erreur ; ESLint + Prettier + `tsc --noEmit` sans erreur.
- [ ] Principes respectés : responsabilité unique (SRP), pas de duplication (DRY), solution la plus simple (KISS), pas de fonctionnalité non demandée (YAGNI).
- [ ] Aucune logique métier dans les vues, serializers ou composants d'interface.
- [ ] Dépendances déclarées dans le manifeste, profondeur ≤ 3, aucun objet commun dupliqué.
- [ ] Tous les textes traduisibles, champs sensibles déclarés et masquables.
- [ ] Événements documentés et testés ; migrations réversibles.
- [ ] Pas de secrets, pas de `print`, journalisation structurée.
- [ ] Matrice de traçabilité complète.
- [ ] Menu latéral déclaré (`side_menu` + `group`), au plus 5 épinglés et 4 catégories, classement ajouté à `docs/menu-lateral.md`, `tests/test_side_menu.py` vert.

Présenter à la fin : corrections faites, points ouverts, décisions attendues de l'utilisateur.

---

## Annexe — Patrons de conception Omni

| Code | Patron | Quand l'utiliser | Mise en œuvre |
|------|--------|------------------|---------------|
| T1 | **Type configurable** | Un objet existe en plusieurs sortes au comportement différent (types de documents, de courriers, de contrats) | Modèle `<Objet>Type` : code, nom, icône, couleur, préfixe et gabarit de code, niveau d'accès par défaut, validation ou signature requise, durée de conservation, règles spécifiques, `is_system`, `is_active`, ordre. Le service lit le type, jamais une constante |
| T2 | **Profil de métadonnées** | Les champs varient selon le type et le client | `MetadataDefinition` (code, type de donnée, validation, options, liste de référence, recherchable) + `MetadataTemplate` + `<Type>MetadataProfile` (obligatoire, visible, lecture seule, défaut, validation, ordre) + `ReferenceList` / `ReferenceValue` ; validation dynamique |
| T3 | **Hiérarchie d'emplacements** | Objets physiques à localiser | Bâtiment → étage → salle → rayonnage → contenant (ou arbre générique `Location` typé), dimensions, capacité, position, code-barres, rattachement aux organisations |
| T4 | **Mouvement tracé** | Prêt, réservation, transfert, versement | Objet mouvement avec opérateur et demandeur (et leurs organisations), dates prévues et effectives, statut énuméré, étapes horodatées (reçu, approuvé, intégré : qui et quand) |
| T5 | **Panier / chariot** | Actions sur des sélections hétérogènes | Chariot typé, public ou privé, organisation propriétaire, tables de liaison par type d'objet, actions groupées déclarées |
| T6 | **Garde-fou de suppression** | Données à valeur de preuve ou référentiels utilisés | `ArchivableModel`, refus applicatif et déclencheur en base, suppression logique, cascade contrôlée |
| T7 | **Version et verrou** | Documents modifiables à plusieurs | Numéro de version, version courante, parent, notes ; check-out / check-in ; restauration ; nombre max de versions |
| T8 | **Signature** | Documents à valeur juridique | Statut de signature, signataire, date, données et empreinte, révocation avec date et motif |
| T9 | **Interopérabilité normalisée** | Domaine avec formats d'échange | Services d'export et d'import par format, rapport d'erreurs, test aller-retour |
| T10 | **Cloisonnement, délégation, intérim** | Partout | `entity` sur chaque objet, gestionnaire de requêtes cloisonné, accès inter-entités explicite ; délégations et intérims datés |
| T11 | **Valeurs par défaut idempotentes** | Tout module avec référentiels | `defaults.py`, `get_or_create` par code, aucun écrasement, compteurs, test dédié |
| T12 | **Fichier protégé** | Toute pièce jointe | Stockage privé, URL signées à durée limitée, contrôle du type et de la taille, vignette, extraction de texte pour la recherche, compteur de consultations |

## Mode add-on

Mêmes étapes, limitées à ce que l'add-on ajoute : ses fonctionnalités, **ses paramètres** (section « Add-ons » de la configuration du parent), ses contrôles de configuration, ses écrans. Le manifeste déclare `module:` (parent), son statut (obligatoire, facultatif, conditionnel et sa condition), ses points d'extension utilisés et ses propres tables préfixées. L'add-on ne modifie jamais le code du parent : il s'abonne à ses événements et points d'extension.

## Mode reprise (ERP-Ultima ou code existant)

Inventorier d'abord le code ou le schéma. En déduire les fonctionnalités, les valeurs en dur à transformer en paramètres, les diagrammes et le modèle ; signaler les écarts avec ces règles ; proposer un plan de refonte avant d'écrire du code.