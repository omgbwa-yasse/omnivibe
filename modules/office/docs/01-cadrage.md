# 147 Bureau — Cadrage

Validé le 29/12/2026.

- **Problème résolu** : les documents de travail sont dispersés (postes, clés USB, messageries) et circulent en copies. Le Bureau donne à chaque personne un espace pour ses documents, qu'elle partage et modifie avec d'autres sans quitter Omni.
- **Type** : module transversal de collaboration, sans dépendance. Les éditeurs sont des add-ons facultatifs.
- **Utilisateurs** : tout le personnel ; les personnes extérieures, en lecture, par un lien daté.
- **Volumes visés** : quelques centaines de personnes par entité, 2 Go chacune par défaut, une dizaine de personnes à la fois sur un document.

| Add-on | Apport |
|---|---|
| `office_notes` | Notes |
| `office_word` | Documents texte, .docx |
| `office_sheets` | Feuilles de calcul, .xlsx et .csv |
| `office_slides` | Présentations, .pptx |
| `office_workplaces` | Documents des espaces de travail (137) ouverts dans ces éditeurs |
| `office_archives` | Archivage (14) des documents en PDF/A ou TIFF |

## Décisions
- Éditeurs intégrés à Omni, sans serveur OnlyOffice ni Collabora à installer.
- Le fichier Office reçu est toujours gardé tel quel et reste téléchargeable, car un éditeur ne reprend pas tout ce qu'un fichier peut contenir.
- L'assistant vient du socle IA commun : ni le module ni ses add-ons ne contiennent de code IA. Rien n'entre dans un document sans l'accord de la personne.

## Hors périmètre
Macros, tableaux croisés dynamiques, animations et transitions, suivi des modifications de Word (remplacé par les suggestions), travail hors connexion.
