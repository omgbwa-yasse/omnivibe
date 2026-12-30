# 147 Bureau — Traçabilité

Tests : `modules/office/tests/test_office.py`, sauf mention contraire.

| Fonctionnalité | Règles | Service | Adresse (`/api/v1/office/`) |
|---|---|---|---|
| F01 | RG05, RG08 | `document_rules`, `trash`, `purge`, `remove_folder` | `home`, `tree`, `folder`, `doc/<id>` |
| F02, F03 | RG04, RG06, RG07, RG09 | `receive`, `open_in_editor` | `upload`, `doc/<id>/do/open` |
| F04, F05 | RG04 | `duplicate`, `create` | `doc/<id>/do/duplicate`, `new` |
| F06 | RG01, RG02, RG03, RG10 | `share`, `rank`, `need` | `doc/<id>/shares`, `folder/<id>/shares` |
| F07 | RG11 | `make_link` | `doc/<id>/do/link`, `public/<jeton>` |
| F08 | RG12, RG13 | `seed_live`, `push`, `save_live` | `doc/<id>/sync`, `seed`, `snapshot` |
| F09 | RG14 | `add_version`, `restore_version` | `doc/<id>/versions` |
| F10 | RG15 | `add_comment`, `close_comment` | `doc/<id>/comments` |
| F11 | | Socle IA ; `frontend/src/components/office/assistant.tsx` | |
| F12 | RG06 | `export` | `doc/<id>/export/<format>` |
| F13 | RG16 | `hand_over` | `hand-over` |
| F15 | RG18 | `convert.to_pdfa`, `convert.to_tiff` | `doc/<id>/export/pdf` |
| F16 | | `convert.thumbnail` | `doc/<id>/thumb` |

Éditeurs : tests de lecture et d'écriture dans `addons/office_*/tests` ; calcul des formules et modèles de l'éditeur dans `frontend` (`npm run test:office`).
