# Archivage — guide d'administration

Destinataire : l'administrateur du module (droits `archives.manage_plan`, `archives.manage_storage`) et l'administrateur de l'installation.

## Ordre de configuration recommandé

1. **Plan de classement** : Archivage → Plan de classement. Créer les rubriques (C01) et donner à chacune une durée de conservation et un sort final (C02).
2. **Stockage** : Archivage → Stockage. Le disque local convient à un serveur unique ; en grappe ou pour la sauvegarde hors site, choisir S3, OneDrive / SharePoint, Google Drive, Box, Dropbox ou WebDAV, puis **Tester** (C03). Le fournisseur n'est activé qu'après un test réussi.
3. **Taille maximale** (P01) : Configuration → Archivage ; 20 Mo par défaut, plafonnée par `OMNI_MAX_UPLOAD_MB`.
4. **Antivirus** (recommandé) : ajouter `archives_antivirus_clamav` et régler `OMNI_CLAMAV_*`.
5. **Droits** : `dispose_document` et `view_confidential_document` au plus petit nombre.

La liste de contrôle (Plan de classement et bandeau de l'Archivage) indique ce qui manque ; tant qu'elle n'est pas verte, aucun dépôt n'est possible.

## Variables du serveur

| Variable | Rôle |
|----------|------|
| `OMNI_MAX_UPLOAD_MB` | Plafond de taille, appliqué aussi par Next.js |
| `OMNI_SECRETS_KEY` | Clé de chiffrement des identifiants de stockage. **À sauvegarder** ; la changer exige de ressaisir les identifiants |
| `OMNI_CLAMAV_HOST`, `OMNI_CLAMAV_PORT` | Adresse du démon clamd |
| `OMNI_SCAN_FAIL_OPEN` | `1` accepte les fichiers si l'antivirus ne répond pas (déconseillé) |

## Sort final

1. Archivage → **À traiter** : documents clôturés dont la durée est écoulée.
2. **Bordereau d'élimination** (PDF) à faire viser selon la réglementation.
3. Sur chaque fiche : **Détruire** (motif obligatoire) ou **Conserver**. Les fichiers sont effacés ; la notice, les empreintes et le journal restent.

## Recette d'un fournisseur de stockage

Les connecteurs sont testés contre des services simulés. Avant la production, faire un essai avec un compte réel limité à un seul dossier ou bucket (écriture, lecture, suppression).

## Données de démonstration

`python manage.py seed_archives_demo` : plan de classement, documents, courrier numérisé.
