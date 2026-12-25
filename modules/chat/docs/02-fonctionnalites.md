# 15 Messagerie interne — Fonctionnalités et règles

| Règle | Énoncé |
|---|---|
| RG01 | Un canal nommé a un nom de 2 à 80 caractères (lettres, chiffres, - ou _), unique dans l'entité ; son type ne change pas. |
| RG02 | Un canal privé, une discussion et leurs messages ne sont visibles que de leurs membres, administrateurs du module compris ; on n'ouvre une discussion qu'avec des personnes de l'entité. |
| RG03 | Seuls les membres écrivent ; dans un canal d'annonces, seuls ses administrateurs publient (les réponses en fil restent possibles) ; un message n'est pas vide et ne dépasse pas P03 caractères ; une réponse vise un message du même canal. |
| RG04 | Seul l'auteur modifie ou supprime son message, pendant P04 minutes ; une suppression laisse la mention « message supprimé ». |
| RG05 | Un modérateur masque un message avec un motif ; le journal garde qui, quand, pourquoi et un extrait ; l'export d'un canal est journalisé. |
| RG06 | Dans un canal de plus de P08 membres, `@canal` est réservé à ses administrateurs. |
| RG07 | Avec P06, chaque unité active a un canal dont les membres sont les personnes affectées à l'unité ; on ne le quitte pas ; il est archivé avec l'unité. |
| RG08 | Un message direct relie exactement deux personnes, une seule fois ; une discussion de groupe compte au plus P02 personnes ; les membres d'un message direct ne changent pas. |
| RG09 | Un fichier ne dépasse pas P05 Mo ; son empreinte SHA-256 est conservée ; on n'en joint qu'à ses propres messages. |
| RG10 | Les messages plus anciens que P07 jours sont purgés chaque nuit (0 = jamais) ; les messages épinglés sont gardés. |
| RG11 | Un canal archivé est en lecture seule. |
| RG12 | On rejoint librement un canal public ou d'annonces ; un canal privé, sur invitation d'un administrateur ; le dernier administrateur ne quitte pas son canal. |

Notifications : les personnes mentionnées, et les membres d'une discussion (hors sourdine), reçoivent une
notification du module 5 ; une personne en « ne pas déranger » n'en reçoit pas.

Événements : `chat.channel.created`, `chat.channel.archived`, `chat.channel.reactivated`, `chat.message.posted`.
