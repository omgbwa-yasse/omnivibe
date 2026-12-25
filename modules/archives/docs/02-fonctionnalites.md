# 14 Archivage — Étape 2 : spécification fonctionnelle détaillée

Statut : **rédigé a posteriori** (29/11/2026), à partir du code livré, de `03-configuration.md` et de `07-tracabilite.md`.

## 2.1 Arbre des fonctionnalités

```
Archivage
├── F01 Plan de classement et règles de conservation   A01
├── F02 Liste de contrôle « archivage configuré »      A02
├── F03 Stockage (local ou fournisseur externe)        A02
├── F04 Déposer un document                            A03
├── F05 Nouvelle version                               A04
├── F06 Modifier la notice                             A05
├── F07 Clôturer un dossier                            A06
├── F08 Consulter, télécharger                         A07
├── F09 Documents éligibles et bordereau d'élimination A08
├── F10 Sort final : détruire ou conserver             A09, A10
└── F11 Contrôle des fichiers (type, taille, antivirus) A03, A04
```

## 2.2 Grille des fonctionnalités standard

| Fonction standard | Retenue | Remarque |
|-------------------|---------|----------|
| Créer, modifier, consulter | Oui | F04, F06, F08 |
| Supprimer | Non | Destruction réglementée (F10), notice et journal conservés |
| Versions | Oui | F05, empreinte SHA-256 par version |
| Confidentialité | Oui | Titre et fichier masqués sans droit |
| Stockage externe | Add-ons | S3, OneDrive / SharePoint, Google Drive, Box, Dropbox, WebDAV |
| Antivirus | Add-on | ClamAV |
| OCR, recherche plein texte | Non | Add-on prévu |
| Pièce jointe au courrier | Add-on | « Documents numériques » |

## 2.3 Fiches détaillées

### F01 — Plan de classement
- **Acteur** : `archives.manage_plan`.
- Rubriques hiérarchiques (code, intitulé, active), chacune avec une durée de conservation (années) et un sort final : détruire, conserver, revoir. Événement `filing_plan.changed`.

### F02 — Liste de contrôle
- C01 au moins une rubrique active, C02 durée et sort final pour chaque rubrique active, C03 stockage accessible (et antivirus joignable s'il est installé). Tant qu'elle n'est pas verte, le dépôt est refusé et les add-ons qui exigent l'archivage configuré restent inactifs.

### F03 — Stockage
- **Acteur** : `archives.manage_storage`. Disque local par défaut ; un fournisseur externe n'est activé qu'après un test écriture / lecture / suppression réussi. Identifiants chiffrés, jamais renvoyés.

### F04 — Déposer
- **Acteur** : `archives.add_document`. Rubrique, titre, date, confidentiel, fichier. Contrôle F11. Échéance du sort final calculée à la clôture. `document.filed`.

### F05 — Nouvelle version
- **Acteur** : `change_document`, document actif. Les versions précédentes restent téléchargeables. `document.versioned`.

### F06 — Modifier la notice ; F07 — Clôturer
- `change_document`. La clôture fixe la date de départ de la conservation. `document.updated`, `document.closed`.

### F08 — Consulter, télécharger
- `view_document` ; chaque téléchargement est journalisé ; fichiers jamais servis directement.

### F09 — Éligibles et bordereau
- Vue « à traiter » : documents clôturés dont la durée est écoulée. Bordereau d'élimination PDF par entité.

### F10 — Sort final
- `dispose_document`. Détruire : motif obligatoire, échéance atteinte, règle « détruire » ; fichiers effacés après la transaction, notice et empreintes conservées (`document.destroyed`). Conserver définitivement (`document.kept`).

### F11 — Contrôle des fichiers
- Type reconnu sur le contenu (PDF, images, bureautique), taille ≤ P01 (plafonnée par `OMNI_MAX_UPLOAD_MB`), antivirus si installé (fichier infecté refusé ; antivirus injoignable → refus, sauf `OMNI_SCAN_FAIL_OPEN=1`).

## 2.4 Règles de gestion

| Code | Règle |
|------|-------|
| RG01 | Aucun dépôt tant que la liste de contrôle n'est pas verte. |
| RG02 | Chaque rubrique active a une durée de conservation et un sort final. |
| RG03 | Seul un document actif reçoit une nouvelle version ou se clôture. |
| RG04 | Destruction : document clôturé, échéance atteinte, motif obligatoire. |
| RG05 | La notice, les empreintes et le journal survivent à la destruction. |
| RG06 | Titre et fichier confidentiels masqués sans `view_confidential_document`. |
| RG07 | Type de fichier déterminé par sa signature, jamais par l'extension. |

## 2.5 Notifications

Aucune au MVP (documents arrivés à échéance : module 5).

## 2.6 Rapports et indicateurs

Bordereau d'élimination (PDF) ; vue des documents éligibles au sort final.

## 2.7 Droits par défaut

| Poste (démonstration) | Droits |
|-----------------------|--------|
| Secrétaire général | Tous (il joue aussi l'archiviste) |
| Agent du courrier | `view_document`, `add_document`, `change_document` |
| Chefs de service | `view_document`, `add_document` |
| Maire | `view_document`, `view_confidential_document` |
