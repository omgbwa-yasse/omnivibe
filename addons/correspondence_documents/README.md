# Add-on « Documents numériques » (`correspondence_documents`)

Add-on **facultatif** du module 116 Correspondances (catalogue § 9) : numérisation du courrier et pièces jointes, classées dans les archives.

- **Requiert** : 116 Correspondances (parent) et **14 Archivage configuré** (plan de classement, règles de conservation, stockage)
- **Version** : 0.1.0 — édition Community

## Fonctionnement

- `POST /api/v1/correspondence/mails/{id}/documents` (multipart : `file`, `node_id`, `title`) classe le fichier dans les archives par `archives.file_document`, avec le courrier comme origine (`source_type = correspondence.mail`, numéro en libellé). Un courrier confidentiel donne un document confidentiel.
- `GET` sur la même adresse renvoie `{configured, documents}` : la fiche courrier affiche la section **Pièces jointes**, ou un message tant que l'archivage n'est pas configuré.
- Droits : voir le courrier (`correspondence.view_mail`) **et** déposer dans les archives (`archives.add_document`).

## Contrainte « requis configuré »

C'est le premier add-on qui applique cette règle du catalogue (§ 9) : il interroge `modules.archives.selectors.is_configured(entity)` et refuse le dépôt (422) tant que la liste de contrôle d'Archivage n'est pas complète.

## Règles d'add-on respectées

Aucune modification de Correspondances ni d'Archivage (il ajoute une adresse et utilise leurs interfaces publiques) ; aucune table propre ; désinstaller l'add-on laisse les documents dans les archives.

## Tests

`pytest addons/correspondence_documents` (3 tests) et le parcours web `test_addon_attach_scan_to_a_mail` dans `modules/archives/tests/e2e`.
