# Bureau — Administration

## Mise en route
1. Installez le module, puis au moins un éditeur depuis la Marketplace.
2. Vérifiez P01 et P02 avec la place disponible : place par personne × nombre de personnes.
3. Décidez du partage par lien (P06, P08) et de sa durée (P07).
4. Donnez aux postes les droits du module, puis `office.transfer_document` à la personne qui gère les départs.
5. Planifiez `python manage.py office_daily` chaque nuit.

Pour une entité créée avant l'installation d'un éditeur, installez ses modèles avec `python manage.py omni_defaults --module office_word` (de même pour les autres).

## Plusieurs processus serveur
La présence et les curseurs passent par le cache Django. Avec plusieurs processus, utilisez un cache partagé (Redis) ; sinon chacun ne voit que les personnes servies par le même processus. Les textes, eux, passent par la base et ne sont pas concernés.

## Départ d'une personne
Dans `/office`, **Transférer** donne ses documents à une autre personne. Les partages restent en place. Vous n'accédez pas au contenu.

## Rappels des notes
La tâche planifiée `office_reminders` envoie les rappels toutes les 5 minutes. Sans planificateur en service, aucun rappel ne part.

## Stockage
Les fichiers suivent l'espace de stockage choisi pour l'application (serveur, NAS) et ses copies de sécurité.

## Archivage
L'add-on `office_archives` demande l'Archivage configuré : plan de classement et règles de conservation. Donnez `archives.add_document` aux postes qui archivent. Les réglages P20 à P23 fixent le format proposé, la copie modifiable et la finesse des TIFF. Un TIFF à 300 points par pouce pèse plusieurs fois le poids du PDF/A : vérifiez la taille maximale des fichiers de l'Archivage.

## Ajouter un éditeur
Un add-on appelle `modules.office.kinds.register` avec un contenu vide, sa validation, son texte et ses formats. Une application qui possède ses propres documents les ouvre ici en ajoutant une entrée à `modules.office.services.SOURCES` : elle donne les droits et reprend le contenu (exemple : `addons/office_workplaces`). Un add-on qui ajoute une action aux documents s'inscrit dans `modules.office.services.EXTRAS` (exemple : `addons/office_archives`).
