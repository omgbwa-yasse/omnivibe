# Mentions dans l'assistant

| Symbole (défaut) | Paramètre | Propose | Effet |
|---|---|---|---|
| `@` | P13 `mentions.app_sign` | les applications installées pour l'entité | la réponse porte sur cette application ; seuls ses outils sont proposés au modèle quand ils sont listés un par un |
| `__` | P14 `mentions.person_sign` | les personnes des entités que l'utilisateur voit, celles de sa propre organisation d'abord | le modèle reçoit le nom, l'identifiant, le poste et l'entité de la personne |

Fonctionnement :
- Les flèches parcourent les suggestions. Entrée ou Tab insère la mention, Échap ferme la liste. Entrée seule envoie le message.
- Plusieurs mentions sont possibles dans un message.
- Seul le dernier message de l'utilisateur oriente la réponse suivante.

Choix des symboles :
- Les symboles se choisissent dans des listes fermées, pour éviter les lettres et les espaces.
- Si les deux symboles sont identiques, ou si l'un commence par l'autre, les valeurs par défaut s'appliquent.

Droits :
- Les droits ne changent jamais : un outil s'exécute toujours avec les droits de l'utilisateur.
- Une application désactivée n'est pas proposée.
- Une personne qu'il ne peut pas voir n'est pas reconnue.

`@IA` reste réservé à la mention de l'IA dans la messagerie interne (module 140).
