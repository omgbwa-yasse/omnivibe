# 123 Import et migration

Module du noyau : un assistant qui importe un fichier **Excel (.xlsx) ou CSV** dans les modules, en trois étapes :

1. choisir le type d'import et le fichier ;
2. vérifier la colonne utilisée pour chaque champ (proposée automatiquement) ;
3. **simuler** (rien n'est enregistré), puis **importer**.

## Fonctionnement

- **Registre** dans le noyau (`omni/imports.py`) : chaque module déclare ce qu'il accepte (`Importer` : colonnes, alias, droit requis) et crée chaque ligne **par ses propres services**. Droits, validations, doublons, journal et événements sont donc ceux de la saisie à l'écran.
- **Correspondance automatique** : par nom, libellé ou alias de colonne, sans tenir compte de la casse, des accents ni des espaces (« E-mail », « Courriel », « Raison sociale »…).
- **Ligne par ligne** : une ligne refusée n'empêche pas les autres ; chaque refus est rapporté avec son numéro de ligne et le motif.
- **Simulation** : tout est exécuté puis annulé ; aucun événement n'est émis. L'import n'est possible qu'avec la correspondance qui vient d'être simulée.
- **Traçabilité** : chaque import terminé garde l'auteur, le fichier, la date, les nombres créés et refusés et les motifs (200 au plus), et figure au journal. Les cellules lues sont effacées une fois l'import terminé ; les analyses non importées sont supprimées après un jour.
- **Sécurité des fichiers** : 5 Mo et 5 000 lignes au plus ; .xlsx vérifié par sa signature et lu sans formules (`data_only`) ; CSV en UTF-8 ou Windows-1252, séparateur `;`, `,` ou tabulation détecté. Seul l'auteur d'un import peut le voir et l'exécuter.

## Imports livrés

| Import | Module | Droit | Remarques |
|--------|--------|-------|-----------|
| Contacts | 9 | `contacts.add_contact` | Organisations puis personnes ; la colonne « Organisation » rattache une personne ; doublons refusés avec le nom du contact proche |
| Tâches | 12 | `tasks.add_task` | Priorité (basse, normale, haute), échéance JJ/MM/AAAA ou date Excel |
| Plan de classement | 14 | `archives.manage_plan` | Parents avant enfants ; sort final détruire, conserver ou revoir |

## API et écran

- `GET /api/v1/imports/importers?entity=` : les imports permis à l'utilisateur.
- `POST /imports/analyse` (multipart : `entity`, `importer`, `file`).
- `GET /imports/{id}`.
- `POST /imports/{id}/run` avec `{mapping, dry_run}`.
- `GET /imports/jobs?entity=`.
- Écran **Import** (`/imports`, lien depuis Configuration).

## Ajouter un import

Écrire `importer.py` dans le module : `Importer(code, module, label, permission, fields=[Column(...)], create=create_row)`. `create_row(actor, entity_id, row, context)` appelle le service de création du module et lève `ValidationError` pour une ligne invalide. L'inscrire dans `ready()` avec `omni.imports.register`. Outils fournis : `choice` (valeurs d'un tableur → énumération) et `parse_date`.

## Contrôles (29/11/2026)

- pytest (projet) : 398 tests réussis, 22 ignorés.
- Module : 15 tests ; couverture : services 99 %, lecture 95 %, API 95 %.
- ruff, mypy, `check-deps`, migrations, tsc, ESLint, Prettier : aucune erreur.
- Essai réel : fichier Excel de 4 contacts, avec en-têtes « Nature », « Raison sociale », « Société », « E-mail ».
  - Les colonnes sont reconnues automatiquement.
  - La simulation donne 2 créations et 2 refus (nom vide, doublon de « ENEO Cameroun ») ; l'import donne le même résultat.
  - La personne est rattachée à son cabinet ; les deux contacts sont trouvés par la recherche globale.

## Limites

- Pas de mise à jour de fiches existantes : création seulement.
- Reprise depuis Sage, QuickBooks,   et ERP-Ultima : add-ons prévus (formats et correspondances propres).
- Traitement synchrone : 5 000 lignes au plus, en attendant un planificateur (Celery).
- Pas encore de parcours web Playwright pour l'assistant.