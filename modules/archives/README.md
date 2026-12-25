# 14 Archivage / GED (`archives`)

Plan de classement et règles de conservation, dépôt de documents avec contrôle des fichiers et empreinte SHA-256, versions, téléchargements journalisés, clôture, sort final (destruction tracée ou conservation définitive) et bordereau d'élimination imprimable. Objet commun « Document » : le courrier numérisé y est classé par l'add-on [correspondence_documents](../../addons/correspondence_documents/README.md).

- **Type** : module transversal (Collaboration), édition Community, LGPL-3.0
- **Requiert** : rien hors noyau (profondeur 0)
- **Configuration exigée** : plan de classement, règle de conservation sur chaque rubrique active, stockage accessible (`GET /api/v1/archives/plan/checklist`). Tant qu'elle est incomplète, le dépôt et les add-ons « Archivage configuré » sont inactifs. Si un antivirus est installé, il doit répondre.
- **Version** : 0.2.0 — voir [CHANGELOG.md](CHANGELOG.md)

## Documentation

| Étape | Document |
|-------|----------|
| 1 Cadrage | [docs/01-cadrage.md](docs/01-cadrage.md) |
| 2 Activités (A01–A10) | [docs/04-activites.md](docs/04-activites.md) |
| 3 États | [docs/05-etats.md](docs/05-etats.md) |
| 4 Classes | [docs/06-classes.md](docs/06-classes.md) |
| 5 Manifeste | [omni_manifest.yaml](omni_manifest.yaml) |
| 9 Traçabilité, qualité, sécurité des fichiers | [docs/07-tracabilite.md](docs/07-tracabilite.md) |
| Guide utilisateur | [docs/utilisateur.md](docs/utilisateur.md) |

## Droits

| Droit | Permet |
|-------|--------|
| `archives.view_document` | Consulter, télécharger (journalisé) |
| `archives.add_document` | Déposer |
| `archives.change_document` | Modifier la notice, ajouter une version, clôturer |
| `archives.dispose_document` | Sort final : détruire, conserver |
| `archives.manage_plan` | Plan de classement et règles de conservation |
| `archives.manage_storage` | Fournisseur de stockage (S3, OneDrive, Drive, Box, Dropbox, WebDAV) |
| `archives.view_confidential_document` | Titre et contenu des documents confidentiels |

## API

| Méthode | Chemin | Activité |
|---------|--------|----------|
| GET / POST / PATCH | `/api/v1/archives/plan[/{id}]` ; `…/plan/checklist?entity=` ; `…/plan/permissions?entity=` | A01, A02 |
| GET | `/api/v1/archives/documents?entity=&q=&node_id=&status=&due=true&source_type=&source_id=` | A07, A08 |
| POST | `/api/v1/archives/documents` (multipart : `file`, `title`, `node_id`, `document_date`, `confidential`) | A03 |
| GET / PATCH | `…/documents/{id}` | A07 / A05 |
| POST | `…/{id}/versions` (multipart), `…/{id}/close`, `…/{id}/destroy_files` (`reason`), `…/{id}/keep` | A04, A06, A09, A10 |
| GET | `…/{id}/download[?version=]`, `…/{id}/history`, `…/documents/disposal-list?entity=` (PDF) | A07, A08 |
| GET | `/api/v1/archives/storage?entity=` (fournisseurs installés, configurations, actif) | A02 |
| POST | `…/storage` (`entity_id`, `provider`, `options`, `secrets`), `…/storage/test?entity=`, `…/storage/use-local?entity=` | A02 |

## Stockage externe et antivirus (add-ons)

Le module ne connaît aucun service cloud : il passe par deux points d'extension, `storage_providers` et `files.scanner`. Chaque version de document mémorise le fournisseur qui la détient, donc changer de fournisseur ne casse jamais la lecture des fichiers existants.

| Add-on | Apporte |
|--------|---------|
| [archives_storage_s3](../../addons/archives_storage_s3/README.md) | Amazon S3 et compatibles (MinIO, Wasabi, Scaleway, OVHcloud, B2) |
| [archives_storage_onedrive](../../addons/archives_storage_onedrive/README.md) | OneDrive / SharePoint (Microsoft Graph) |
| [archives_storage_gdrive](../../addons/archives_storage_gdrive/README.md) | Google Drive (compte de service) |
| [archives_storage_box](../../addons/archives_storage_box/README.md) | Box |
| [archives_storage_dropbox](../../addons/archives_storage_dropbox/README.md) | Dropbox |
| [archives_storage_webdav](../../addons/archives_storage_webdav/README.md) | WebDAV (Nextcloud, ownCloud, serveur Windows…) |
| [archives_antivirus_clamav](../../addons/archives_antivirus_clamav/README.md) | Analyse ClamAV à l'envoi (fail-closed) |

Écran : `/archives/storage` (fournisseur actif, test de connexion, retour au disque local). Les identifiants sont chiffrés (`OMNI_SECRETS_KEY`) et ne sont jamais renvoyés par l'API.

## Pour les autres modules

`services.archive.file_document(..., source=("monmodule.objet", id, libellé))` classe un fichier rattaché à un de vos objets ; `selectors.is_configured(entity_id)` est l'interface publique de la contrainte « Archivage configuré ». Événements : `filing_plan.changed`, `document.filed`, `document.versioned`, `document.updated`, `document.closed`, `document.destroyed`, `document.kept`.

## Réglages

`OMNI_MEDIA_ROOT` (dossier des fichiers, défaut `media/`), `OMNI_MAX_UPLOAD_MB` (défaut 20), `OMNI_SECRETS_KEY` (clé Fernet des identifiants de stockage ; à défaut, dérivée de `SECRET_KEY`), `OMNI_CLAMAV_HOST` / `OMNI_CLAMAV_PORT` (add-on antivirus), `OMNI_SCAN_FAIL_OPEN=1` (accepter un fichier si l'antivirus ne répond pas — déconseillé).

## Démonstration et tests

```bash
python manage.py seed_archives_demo     # après seed_correspondence_demo
pytest modules/archives addons          # stockage et antivirus simulés (moto, faux serveurs, faux clamd)
OMNI_E2E_URL=http://127.0.0.1:3000 pytest modules/archives/tests/e2e
```
