# Add-on « Versement des documents d'espace » (137 → 14)

Verse la version courante d'un document d'un espace de travail dans une rubrique du plan de classement de
14 Archivage, avec son fichier et son empreinte (vérifiée). Un document n'est versé qu'une fois ; la pièce
d'archive garde sa source (`workplaces.document`, numéro de l'espace, nom et version).

- Requiert : 137 Espaces de travail, 14 Archivage **configuré**.
- Qui : un administrateur de l'espace (ou `workplaces.view_all`) ayant le droit de classer dans 14.
- API : `GET /api/v1/workplaces_archives/<espace>/candidates`,
  `POST /api/v1/workplaces_archives/<espace>/file` `{"node_id": …, "document_ids": [...]}`.
- Paramètre P40 : rubrique de versement automatique quand un espace est archivé (0 = jamais).
- Règles : AR1 14 configuré · AR2 droits · AR3 versions courantes hors corbeille · AR4 empreinte identique.
- Tests : `addons/workplaces_archives/tests` (3).
