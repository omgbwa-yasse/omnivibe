# 121 Moteur de documents

Module du noyau : l'en-tête et les mentions obligatoires de chaque entité, les modèles de documents des modules, et la production PDF, sans bibliothèque externe.

## Interface publique (pour les autres modules)

```python
from modules.documents.registry import define             # dans AppConfig.ready()
from modules.documents.services import render_text, render_pdf, legal_number

define("correspondence_receipt", module="correspondence", name="Accusé de réception",
       subject="Accusé de réception — {{ mail.number }}", body="…{{ correspondent.name }}…",
       fields={"mail.number": "Numéro", "correspondent.name": "Expéditeur"}, sample={…})

pdf = render_pdf(entity_id=e, code="correspondence_receipt", context={"mail": {...}, "correspondent": {...}})
subject, body = render_text(entity_id=e, code="…", context={...})      # courriel, notification
number = legal_number(entity_id=e, name="sales.invoice", pattern="FA-{YYYY}-{SEQ:5}")   # dans la transaction
```

- **Champs** : `{{ nom }}` ou `{{ objet.champ }}`, toujours disponibles : `{{ entity.name }}`, `{{ today }}`. Substitution simple, sans logique : un modèle écrit par un administrateur ne peut pas exécuter de code.
- **Version de l'entité** : chaque entité peut réécrire un modèle livré, avec les seuls champs déclarés, et revenir au texte livré.
- **PDF** : A4, Helvetica (accents français), retour à la ligne, en-tête sur chaque page, mentions obligatoires au pied, pagination.

## Utilisé par

- **116 Correspondances** : accusé de réception d'un courrier entrant (fiche du courrier).
- **14 Archivage** : bordereau d'élimination, avec l'en-tête et les mentions de l'entité.

## API et écran

`GET|PUT /api/v1/documents/letterhead?entity=`, `GET /documents/templates?entity=`, `PUT|DELETE /documents/templates/{code}?entity=`, `POST /documents/templates/{code}/preview?entity=` (PDF). Écran **Documents** (`/documents`, lien depuis Configuration). Droit `documents.admin` pour modifier.

Documentation : [docs/02-fonctionnalites.md](docs/02-fonctionnalites.md), [docs/07-tracabilite.md](docs/07-tracabilite.md), [docs/administration.md](docs/administration.md).
