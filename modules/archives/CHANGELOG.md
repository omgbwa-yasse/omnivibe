# Changelog — 14 Archivage / GED

## [Non publié] — 2026-11-29

### Ajouté
- **Bordereau d'élimination** : en-tête et mentions obligatoires de l'entité (module 121) ; le générateur PDF est désormais celui du moteur de documents.
- Les fichiers PowerPoint (.pptx) sont acceptés.

### Corrigé
- L'aperçu d'une fiche montre la dernière version, et non la première.

## [0.2.1] — 2026-11-29

### Ajouté
- Paramètre P01 « taille maximale d'un fichier » par entité, plafonné par la limite du serveur.
- Contrôles de configuration C01–C03 exposés par le moteur commun (reprise de la liste de contrôle existante).
- `docs/03-configuration.md` ; documents renumérotés (04 à 07).

## [Non publié] — 2026-11-29

### Ajouté
- **Bordereau d'élimination** : en-tête et mentions obligatoires de l'entité (module 121) ; le générateur PDF est désormais celui du moteur de documents.

## [0.2.0] — 2026-11-29

Stockage externe, antivirus et bordereau d'élimination.

### Ajouté
- Point d'extension `storage_providers` : fournisseur actif par entité (`StorageConfig`), test de connexion avant activation, retour au disque local. Chaque version mémorise son fournisseur (`provider`, `storage_ref`) : changer de fournisseur ne casse aucun fichier existant.
- Add-ons : S3 et compatibles, OneDrive/SharePoint, Google Drive, Box, Dropbox, WebDAV.
- Chiffrement des identifiants (Fernet, `OMNI_SECRETS_KEY`) ; secrets en écriture seule, jamais renvoyés par l'API.
- Point d'extension `files.scanner` et add-on ClamAV (`INSTREAM`, fail-closed par défaut) ; l'élément « antivirus » apparaît dans la liste de contrôle quand un scanner est installé.
- Droit `archives.manage_storage` ; API `/archives/storage` (`GET`, `POST`, `test`, `use-local`) ; `permissions` expose `manage_storage` et `dispose`.
- Bordereau d'élimination PDF (`GET /archives/documents/disposal-list?entity=`, écrit sans dépendance externe) et bouton sur « Sort final à appliquer ».
- Écran `/archives/storage` : fournisseur actif, formulaire par fournisseur, test, retour au disque local.
- Tests : 7 add-ons (S3 via moto, Graph/Drive/Box/Dropbox/WebDAV simulés, faux clamd avec EICAR) ; chemins d'erreur du stockage (fournisseur factice) — services couverts à 99 % ; parcours web « stockage refusé si injoignable » et « bordereau PDF ».

### Corrigé
- Une option de fournisseur laissée vide prend sa valeur par défaut (le chiffrement S3 `AES256` n'était pas appliqué).
- Écran Stockage : l'identifiant `provider` était porté à la fois par le titre et la liste déroulante (libellé « Fournisseur » mal associé).
- Traductions françaises des messages de stockage, d'antivirus et du bordereau.

## [Non publié] — 2026-11-29

### Ajouté
- **Bordereau d'élimination** : en-tête et mentions obligatoires de l'entité (module 121) ; le générateur PDF est désormais celui du moteur de documents.

## [0.1.0] — 2026-11-29

Première version, construite avec le skill omni-module-builder (pipeline complet, docs/01 à 05).

### Ajouté
- Plan de classement hiérarchique avec règles de conservation (durée, sort final) et liste de contrôle « Archivage configuré ».
- Documents (`OmniModel`, UUID) : dépôt multipart, contrôle du type par signature, 20 Mo, empreinte SHA-256, chemin de stockage opaque, versions.
- Cycle : clôture (échéance calculée), destruction tracée (fichiers effacés après commit, notice et empreintes gardées), conservation définitive ; documents éligibles au sort final.
- Téléchargement par l'API, journalisé, relayé par Next.js sans exposer le jeton.
- Droits `archives.*`, masquage des documents confidentiels, journal, événements après commit, traductions, `seed_archives_demo`.
- Écrans : liste par rubrique, sort final, plan de classement, dépôt, fiche avec versions et historique.
- Tests : 38 + 5 parcours web.
