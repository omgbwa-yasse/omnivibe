# Add-on Espaces de travail dans la messagerie (`chat_workplaces`)

Une fois l'add-on installé, la messagerie interne (`/chat`) a deux onglets : **Messagerie** (les canaux du chat) et **Espaces de travail**.

Dans l'onglet Espaces de travail :
- la liste montre les conversations des espaces dont on est membre : les canaux de l'espace, plus les discussions de groupe et privées auxquelles on participe. La plus récente est en tête, avec l'espace, le dernier message et le nombre de messages non lus ;
- un clic ouvre la conversation. On peut y répondre directement, avec Entrée pour envoyer et Maj+Entrée pour aller à la ligne, et mentionner quelqu'un avec @nom ;
- l'écran se rafraîchit toutes les 5 secondes, comme le chat.

## Règles
Ce sont celles des espaces de travail (module 137) : l'add-on ne fait que relayer.
- On ne voit que les espaces dont on est membre, et seulement s'ils sont actifs : un espace archivé disparaît de la liste.
- Pour écrire, il faut au moins le rôle Contributeur dans un canal, ou être participant d'une discussion. Un simple Lecteur peut lire, mais pas répondre.
- Les mentions, l'événement « message publié » et les notifications de l'espace fonctionnent comme si l'on écrivait depuis l'espace.

## API
- `GET /api/v1/chat_workplaces/conversations?entity=`
- `GET /api/v1/chat_workplaces/conversations/<id>/messages` : les 50 derniers messages ; ouvrir la conversation la marque comme lue.
- `POST` sur la même adresse, avec `{body}`, envoie un message.

Pas de table propre : l'add-on se désinstalle sans aucune perte de données.
