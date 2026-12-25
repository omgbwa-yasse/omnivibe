# 81 Omni Studio — Étape 2 : spécification fonctionnelle

Statut : **livré** (29/11/2026). Cadrage : `01-cadrage.md` ; référentiel : `01b-referentiel.md`.

## 2.1 Arbre des fonctionnalités

| Code | Fonctionnalité | Activité | MoSCoW |
|------|----------------|----------|--------|
| F01 | Créer un module (code `x_…`) | A01 | Doit |
| F02 | Objets, dont objets d'extension d'un objet natif (lecture seule) | A02 | Doit |
| F03 | Champs typés : texte, nombre, montant, date, oui/non, choix, lien, formule, courriel, téléphone ; obligatoire, recherchable, donnée personnelle | A03 | Doit |
| F04 | Règles « quand… si… alors… » : remplir un champ, refuser, notifier, créer un enregistrement du module | A04 | Doit |
| F05 | Enregistrements : validation, formules, numérotation, historique, masquage des données personnelles, archivage | A05 | Doit |
| F06 | Application générée : liste et formulaire à partir des définitions | — | Doit |
| F07 | Paquet signé et versionné (SemVer, licence SPDX) | A06 | Doit |
| F08 | Publication communautaire avec relecture | A07, A08 | Doit |
| F09 | Installation, mise à jour (même éditeur, version supérieure), duplication | A09, A10 | Doit |
| F10 | Recherche globale et outils de l'assistant IA sur les objets Studio | — | Doit |
| F11 | Glisser-déposer des écrans, Kanban, calendrier, rapports graphiques, portail | — | Version suivante / add-ons |

## 2.3 Fiches principales

### F02 — Objet d'extension (décision : Studio ne modifie que ses modules)
- Un objet peut **compléter** un objet natif (contact, article, tâche, courrier, document) : chaque enregistrement est rattaché à une fiche native de la même entité.
- La fiche native n'est **jamais modifiée**. Un champ « lien » peut aussi viser un objet natif, en lecture seule.
- **Critère** : étant donné un objet d'extension de contact, quand on crée une fiche sans contact de l'entité, alors elle est refusée ; et le contact n'est jamais modifié.

### F04 — Règles
- **Déclencheur** : création, modification ou les deux.
- **Condition et valeurs** : dans le langage borné, avec uniquement les champs de l'objet.
- **Actions** : remplir un champ, refuser (message), me notifier, créer un enregistrement **d'un objet du même module**.
- **Limites** : 3 niveaux d'enchaînement au plus ; une erreur à l'exécution est journalisée (`RuleRun`), sans bloquer l'enregistrement.
- **Critère** : une règle qui viserait un objet hors du module est refusée à la conception.

### F07 à F09 — Paquets
- **Empaqueter** : produit un document `omni-studio-package/1` (définition, version, licence, auteur, notes), d'empreinte SHA-256 et signé en **Ed25519** par la clé de l'installation.
- **Proposer** : envoie le paquet en relecture ; l'administrateur de l'installation publie ou refuse (motif obligatoire). Un module propriétaire ne peut pas être publié pour la communauté.
- **Installer** : vérifie l'empreinte et la signature. Le module installé est en **lecture seule**, ce qui lui permet de recevoir les mises à jour ; on le **duplique** pour l'adapter.
- **Mettre à jour** : même éditeur et version supérieure. Les champs sont ajoutés ou archivés, jamais supprimés ; un changement de type incompatible est refusé.
- **Critères** : un paquet modifié (même ré-empreinté) est refusé ; une version déjà installée est refusée.

## 2.4 Règles de gestion

| Code | Règle |
|------|-------|
| RG01 | Studio ne modifie que les modules qu'il a créés ; les objets natifs sont seulement lus |
| RG02 | Codes de modules `x_…`, immuables |
| RG03 | Champ utilisé : pas de changement de type incompatible ; suppression = archivage |
| RG04 | Formules et conditions : langage borné, sans exécution de code, champs de l'objet uniquement |
| RG05 | Règles limitées aux objets du module, 3 niveaux au plus |
| RG06 | Droits par objet dans le moteur du noyau : `studio.<module>.<objet>.view/add/change/delete/view_personal` ; les postes qui conçoivent les reçoivent à la création de l'objet |
| RG07 | Paquet vérifié (SHA-256 + Ed25519) avant installation |
| RG08 | Publication publique après relecture par l'administrateur de l'installation |
| RG09 | Modules installés en lecture seule ; duplication pour les adapter |

## 2.7 Droits

| Action | Droit |
|--------|-------|
| Concevoir | `studio.design` |
| Empaqueter, proposer | `studio.publish` |
| Installer | `studio.install` |
| Relire et publier | administrateur de l'installation |
| Utiliser un objet | `studio.<module>.<objet>.<action>` |