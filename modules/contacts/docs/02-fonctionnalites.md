# 9 Contacts — Étape 2 : spécification fonctionnelle détaillée

Statut : **rédigé a posteriori** (29/11/2026), à partir du code livré et de la matrice `07-tracabilite.md`. Ce document décrit l'existant ; il n'ajoute aucune fonctionnalité.

## 2.1 Arbre des fonctionnalités

```
Contacts
├── F01 Créer une fiche (personne ou organisation)      A01
├── F02 Détecter les doublons                           A02
├── F03 Modifier une fiche                              A03
├── F04 Archiver, réactiver                             A04, A05
├── F05 Fusionner deux fiches                           A06
├── F06 Rechercher, filtrer                             A07
├── F07 Consulter la fiche et son historique            A08
└── F08 Protection des données personnelles             A08
```

## 2.2 Grille des fonctionnalités standard

| Fonction standard | Retenue | Remarque |
|-------------------|---------|----------|
| Créer, modifier, consulter | Oui | F01, F03, F07 |
| Supprimer | **Non** | Remplacé par l'archivage : une fiche peut être citée par un courrier (`DELETE` → 405) |
| Archiver, réactiver | Oui | F04 |
| Fusionner | Oui | F05, dans une même entité |
| Recherche, filtres | Oui | Texte, nature, état, étiquette |
| Étiquettes | Oui | Libres, propres à l'entité |
| Import, export | Non (MVP) | Module 123 Import de données |
| Historique | Oui | Journal du noyau ; noms des champs modifiés, jamais leurs valeurs |
| Consentements | Non (MVP) | Add-on conditionnel prévu |

## 2.3 Fiches détaillées

### F01 — Créer une fiche
- **Acteur** : droit `contacts.add_contact`.
- **Saisie** : nature (personne ou organisation), nom (obligatoire), prénom et organisation de rattachement pour une personne, courriel, téléphone, adresse, pays, étiquettes, notes.
- **Résultat** : fiche à l'état « actif », événement `contact.created`.
- **Acceptation** : nom vide → refus ; doublon probable → refus avec la liste des fiches proches (F02), sauf confirmation explicite.

### F02 — Détecter les doublons
- Règle fixe : même courriel, ou même nom (sans tenir compte de la casse ni des espaces) dans l'entité.
- Affichée pendant la saisie (`GET /contacts/duplicates`) et vérifiée à l'enregistrement (422 `duplicate_of`).

### F03 — Modifier une fiche
- **Acteur** : `contacts.change_contact`.
- Une fiche archivée ou fusionnée ne se modifie pas ; la nature d'une fiche ne change pas après création (champs verrouillés).
- Événement `contact.updated` ; le journal liste les champs modifiés.

### F04 — Archiver, réactiver
- **Acteur** : `contacts.archive_contact`.
- Une fiche archivée reste lisible et citée par les courriers existants, mais ne peut plus être choisie pour un nouveau courrier.
- Événements `contact.archived`, `contact.restored`.

### F05 — Fusionner deux fiches
- **Acteur** : `contacts.merge_contact`.
- La fiche absorbée passe à l'état « fusionné » et pointe vers la fiche conservée ; toutes les références (personnes rattachées, courriers…) sont déplacées vers la fiche conservée.
- Refus : fusion avec soi-même, avec une fiche d'une autre entité, ou avec une fiche déjà fusionnée.
- Événement `contact.merged`.

### F06 — Rechercher, filtrer
- Recherche sur le nom, l'organisation, le courriel ; filtres nature, état, étiquette ; pagination standard.
- Seules les fiches de ses entités sont visibles.

### F07 — Consulter la fiche et son historique
- Les boutons proposés suivent `allowed_actions` (état + droits).
- Historique : qui, quand, quelle action, quels champs.

### F08 — Protection des données personnelles
- Courriel, téléphone, adresse et notes d'une **personne physique** sont masqués par l'API sans le droit `contacts.view_personal_data`. Les coordonnées d'une organisation restent visibles.

## 2.4 Règles de gestion

| Code | Règle |
|------|-------|
| RG01 | Le nom est obligatoire. |
| RG02 | Un doublon probable (même courriel ou même nom dans l'entité) bloque la création sans confirmation. |
| RG03 | Pas de suppression : archivage seulement. |
| RG04 | Une fiche archivée ou fusionnée n'est ni modifiable, ni sélectionnable pour un nouvel objet. |
| RG05 | La fusion est limitée à une entité et déplace toutes les références. |
| RG06 | Les données personnelles d'une personne physique sont masquées sans droit explicite ; le journal n'en copie jamais la valeur. |

## 2.5 Notifications

Aucune au MVP.

## 2.6 Rapports et indicateurs

Aucun au MVP (le nombre de fiches par état est visible par les filtres de la liste).

## 2.7 Droits par défaut

| Poste (données de démonstration) | Droits |
|----------------------------------|--------|
| Secrétaire général | Tous les droits |
| Agent du courrier | `view_contact`, `add_contact`, `change_contact`, `view_personal_data` |
| Chefs de service (technique, état civil) | `view_contact` |
| Maire | `view_contact` (sans données personnelles) |
