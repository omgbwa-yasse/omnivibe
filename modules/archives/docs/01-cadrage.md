# 14 Archivage / GED — Étape 1 : cadrage

Statut : **validé** (choix « Construire 14 Archivage, puis lancer », 29/11/2026). Pas de code existant (`models.py` vide).

## 1. Récapitulatif

| # | Information | Valeur retenue |
|---|-------------|----------------|
| 1 | Module | 14 Archivage / GED, identifiant `archives` |
| 2 | Type | Module transversal (Collaboration). **Objet commun « Document »** (spec § 16) : courrier numérisé (116), dossier contentieux (117), contrat (76) s'y rattachent |
| 3 | Problème résolu | Les documents papier et numériques sont dispersés, introuvables, conservés sans règle ou détruits sans trace |
| 3 | Utilisateurs | Agents (déposent, consultent), archiviste / documentaliste (plan de classement, règles de conservation, sort final), direction (consulte) |
| 4 | Modules requis | Aucun hors noyau (profondeur 0) |
| 4 | Configuration exigée | **Liste de contrôle** (catalogue § 9) : plan de classement, règles de conservation sur chaque rubrique, espace de stockage accessible. Tant qu'elle n'est pas complète, les add-ons qui exigent « Archivage configuré » restent inactifs |
| 5 | Add-ons | Obligatoires (§ 15) : plan de classement et règles de conservation → **intégrés**. Facultatifs : signature électronique, OCR IA, numérisation en masse, archivage probant |
| 5 | Add-on livré avec | `correspondence_documents` (« Documents numériques » de 116) : joindre au courrier ses pièces numérisées, classées dans les archives |
| 6 | Contraintes | Intégrité (empreinte SHA-256 de chaque version) ; destruction seulement après la durée de conservation, tracée, le registre gardant la preuve ; consultation des documents confidentiels restreinte ; chaque téléchargement journalisé |
| 7 | Périmètre MVP | Voir § 2 |

## 2. Périmètre MVP

**Inclus** : plan de classement hiérarchique (code, intitulé, durée de conservation, sort final) ; dépôt d'un document dans une rubrique (fichier, titre, date, confidentialité) ; nouvelles versions ; recherche (titre, rubrique, date) ; téléchargement journalisé ; clôture (départ de la durée de conservation) ; sort final : **destruction** (fichiers effacés, notice et preuve conservées) ou **conservation définitive** ; liste des documents éligibles au sort final ; liste de contrôle de configuration.

**Exclus** : OCR, signature, numérisation par lots, archivage probant (add-ons), recherche plein texte dans les fichiers, stockage objet S3 (le stockage Django est interchangeable).

## 3. Décisions prises par défaut

1. **Droits** : `archives.view_document`, `add_document`, `change_document` (métadonnées, nouvelle version, clôture), `dispose_document` (sort final : détruire, conserver), `manage_plan` (plan de classement), `view_confidential_document`.
2. **Fichiers** : 20 Mo maximum, types acceptés : PDF, images (JPEG, PNG, TIFF), documents bureautiques (DOCX, XLSX, ODT, ODS), texte. Type vérifié sur le contenu, pas seulement sur l'extension.
3. **Durée de conservation** : comptée à partir de la **clôture** du document ; sort final `destroy` (détruire), `keep` (conserver définitivement) ou `review` (réexaminer : l'archiviste choisit).
4. **Clé UUID** (`OmniModel`). Pas de suppression : la destruction efface les fichiers mais garde la notice.
