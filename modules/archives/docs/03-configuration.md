# 14 Archivage — Spécification de la configuration (reprise)

Statut : **implémenté** (29/11/2026), reprise selon la version du skill à 11 étapes.

## Paramètres

| Code | Clé | Libellé | Type | Défaut | Portée | Modifiable par | Validation | Effet | Verrouillé après usage |
|------|-----|---------|------|--------|--------|----------------|------------|-------|------------------------|
| P01 | `upload.max_mb` | Taille maximale d'un fichier (Mo) | Entier | 20 | Organisation, entité | `archives.manage_plan` | 1 à 500 ; plafonné par la limite du serveur `OMNI_MAX_UPLOAD_MB` | Dépôt (A03) et nouvelle version (A04) | Non |

Le stockage (local, S3, OneDrive, Google Drive, Box, Dropbox, WebDAV) reste configuré dans l'écran Stockage : ses identifiants sont des secrets chiffrés, qui ne passent pas par le moteur de paramètres (dont les valeurs sont lisibles et exportables).

Variables du serveur (pas des paramètres de module, déclarées sous `environment:` dans les manifestes) : `OMNI_MAX_UPLOAD_MB`, `OMNI_SECRETS_KEY`, `OMNI_CLAMAV_*`, `OMNI_SCAN_FAIL_OPEN`.

## Données de référence

Le plan de classement et ses règles de conservation sont la donnée de référence du module (écran Plan de classement).

## Contrôles « module configuré »

Les contrôles reprennent la liste de contrôle existante, qui reste l'interface publique des add-ons qui requièrent l'archivage configuré.

| # | Contrôle | Bloquant | Correction |
|---|----------|----------|------------|
| C01 | Au moins une rubrique active | Oui | Plan de classement |
| C02 | Une durée de conservation et un sort final pour chaque rubrique active | Oui | Plan de classement |
| C03 | Espace de stockage accessible | Oui | Stockage |

## Points ouverts

- Types de fichiers acceptés : liste fixe (PDF, images, bureautique) contrôlée par signature ; en faire un paramètre à choix multiple par entité.
- Bordereau d'élimination : l'en-tête et les mentions viennent du moteur de documents (121) ; le tableau lui-même reste mis en page par `disposal.py`.
