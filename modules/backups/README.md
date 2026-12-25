# 141 Sauvegardes par application

Module du noyau. Depuis les paramètres d'une application (« Ouvrir la sauvegarde »), on sauvegarde les données de **cette application** pour **l'entité en cours**, puis on les réimporte au même endroit ou dans une autre entité. Moteur : `omni/backup.py`.

## Contenu d'une sauvegarde
- **Archive principale** `garage-2026-12-23-2257.zip` :
  - `schema.sql` : la structure des tables ;
  - `data.sql` : les fiches en `INSERT`, pour consulter ou reprendre les données dans un autre outil ;
  - `data.jsonl` : les fiches que relit Omni ;
  - `manifest.json` : application et version, migrations, entité, nombre de fiches par table, fichiers, empreintes SHA-256.
- **Archives de fichiers** `…-files-001.zip`, `-002.zip`… contiennent les fichiers liés. Chacune fait au plus la taille réglée en P01 (400 Mo par défaut) ; un fichier plus gros qu'une archive en occupe une à lui seul.
- Seules les fiches de l'entité sont sauvegardées. Une fiche en fait partie si elle porte cette entité, ou si elle dépend d'une fiche parente de la même application qui la porte.

## Import
- **Le SQL n'est jamais exécuté.** Omni relit `data.jsonl` table par table et champ par champ.
- Toutes les empreintes sont vérifiées : une archive modifiée est refusée.
- Une simulation montre d'abord ce qui sera créé, mis à jour, supprimé, refusé ou laissé sans lien, sans rien enregistrer. L'import n'a lieu qu'après confirmation.
- **Restauration** (même entité) :
  - une sauvegarde automatique est faite juste avant ;
  - les fiches sont remises en place sous leur numéro d'origine, donc les liens venant d'autres applications restent valables ;
  - les fiches absentes de la sauvegarde sont supprimées, sauf si une autre application les utilise : elles sont alors gardées, et le rapport le signale.
- **Copie** (autre entité) :
  - de nouvelles fiches sont créées et les liens internes à l'application sont recâblés ;
  - les liens vers d'autres applications (contact, produit…) sont recherchés par code, numéro, e-mail ou nom dans l'entité cible ; introuvables, ils sont laissés vides et signalés.

## Versions (dans le noyau)
- Le manifeste note la version de l'application.
- Une sauvegarde plus récente que la version installée est refusée.
- Une sauvegarde plus ancienne passe par les étapes déclarées par le module dans `<module>/backup.py`, de la forme `UPGRADES = [("0.1.0", "0.2.0", fn)]`, où `fn` reçoit et rend les lignes.
- Un champ supprimé depuis est ignoré et signalé. Un champ ajouté depuis prend sa valeur par défaut.

## Droits et sécurité
- Chaque application a deux droits : `<app>.backup` (sauvegarder et télécharger) et `<app>.restore` (importer). Ils sont dans les profils Administrateur créés à partir de maintenant. Pour un profil Administrateur qui existait déjà, il faut cocher ces droits dans la matrice.
- Les archives sont rangées hors des fichiers publics, dans `var/backups/<n°>/` (réglage `OMNI_BACKUP_ROOT`). Seuls leur auteur et les personnes qui ont le droit d'importer peuvent les télécharger.
- Chaque sauvegarde et chaque import est inscrit au journal d'audit.
- Conservation (P02, 30 jours par défaut) : la tâche `purge_backups` s'exécute chaque nuit, et la dernière sauvegarde de chaque application est toujours gardée.

## API
- `GET /api/v1/backups/<app>?entity=` : contenu, droits et historique ; `POST` avec `{entity}` crée une sauvegarde.
- `GET /backups/jobs/<id>` donne une opération ; `GET /backups/jobs/<id>/files/<nom>` télécharge un fichier.
- `POST /backups/<app>/import` (multipart : `entity`, `main`, `parts`…) lance la simulation ; `POST /backups/jobs/<id>/confirm` lance l'import.

## Fonctionnement
- Les opérations tournent en tâche Celery.
- Sans Redis (développement), elles s'exécutent pendant la requête. La page se rafraîchit seule tant qu'une opération est en cours.
- Les envois d'archives passent par `settings/<app>/backup/upload`. Ce relais est exclu de `src/proxy.ts`, limité à 10 Mo, et transmet le corps en flux, sans le charger en mémoire.

## Pas encore fait
- chiffrement par mot de passe ;
- sauvegardes planifiées ;
- sauvegarde de toutes les applications d'un coup.
