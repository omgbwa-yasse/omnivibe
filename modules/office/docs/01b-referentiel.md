# 147 Bureau — Référentiel

## Formats
| Format | Lecture | Écriture | Limites |
|---|---|---|---|
| .docx (ISO/IEC 29500) | Oui | Oui | Styles, listes, tableaux, images, liens, en-têtes et pieds. Champs, notes de bas de page et formes restent dans le fichier d'origine |
| .xlsx (ISO/IEC 29500) | Oui | Oui | Valeurs, formules, formats, fusions, volets figés, filtres, graphiques. Pas de macros ni de tableaux croisés |
| .pptx (ISO/IEC 29500) | Oui | Oui | Textes, formes, images, tableaux, graphiques, notes. Pas d'animations, de vidéos ni de diagrammes SmartArt |
| .csv | Oui | Oui | Les formules reçues sont neutralisées (elles deviennent du texte) |
| Markdown, texte | Non | Oui | |
| PDF/A-2b (ISO 19005-2) | Non | Oui | Polices libres incorporées, proches de celles d'origine. Emojis et écritures non latines non garantis. Les pages d'un PDF ordinaire deviennent des images avec un texte cherchable |

## Glossaire
| Terme | Nom technique |
|---|---|
| Document | `Document` |
| Dossier personnel | `Folder` |
| Partage avec une personne, une unité ou l'entité | `Share` |
| Lien daté | `ShareLink` |
| Version | `Version` |
| Commentaire, suggestion | `Comment` |
| Modèle | `Template` |
| Éditeur d'un type de document | `kinds.Kind` |

## Dimensions couvertes
| Dimension | Décision |
|---|---|
| Référentiels et types | Modèles de documents ; types apportés par les éditeurs |
| Métadonnées | Nom, description, étiquettes. Pas de profils de métadonnées : c'est l'objet de l'Archivage (14) |
| Entrée | Création, modèle, import, copie |
| Vie | Édition à plusieurs, versions, commentaires, suggestions |
| Physique, mouvements | Sans objet |
| Numérique | Fichier d'origine, images, stockage du module ou NAS |
| Sortie | Corbeille puis purge ; transfert des documents d'une personne qui part |
| Conformité | Aucun écran ne montre à l'administrateur le contenu des documents d'autrui |
| Collaboration | Cœur du module |
| Interopérabilité | Formats ci-dessus |
| Publication | Lien daté, avec ou sans compte |
| Recherche et IA | Recherche dans le texte ; panneau d'aide à l'écriture ; deux outils de lecture pour l'assistant |
| Pilotage | Tableau de bord en volumes |
| Exploitation | Tâche quotidienne, quotas, sauvegardes |
