# 137 Espaces de travail — Fonctionnalités et règles

| Règle | Énoncé |
|---|---|
| RG01 | La fin prévue suit le début ; la couleur est au format `#RRGGBB`. |
| RG02 | L'espace a toujours un propriétaire, son créateur ; il ne change que par « transférer la propriété ». Une invitation ne fait jamais un propriétaire. |
| RG03 | Le nombre de membres actifs ne dépasse pas le quota de l'espace (sinon P02). |
| RG04 | Un document ne dépasse pas P08 Mo et le stockage de l'espace ne dépasse pas son quota (sinon P03). |
| RG05 | Seuls les administrateurs de l'espace gèrent membres et groupes ; on ne voit que les espaces dont on est membre, et les espaces ouverts de l'entité. |
| RG06 | Un espace suspendu, archivé ou fermé est en lecture seule. |
| RG07 | Une invitation vise une personne ou une adresse, pas un membre existant ; elle expire après P04 jours ; seule la personne invitée l'accepte. |
| RG08 | Une demande d'adhésion ne vise qu'un espace ouvert, une seule fois, et un administrateur la tranche. |
| RG09 | Un lien de partage exige l'option de l'espace, le paramètre P05, le droit de partager ; il dure au plus P06 jours, son jeton est haché, il est révocable. |
| RG10 | Un dossier ou document restreint n'est vu que des personnes et groupes autorisés et des administrateurs ; un dossier n'est pas dans lui-même. |
| RG11 | Un fichier de même nom au même endroit devient une nouvelle version ; un document verrouillé par quelqu'un d'autre ne change pas ; le verrou se libère après P09 heures. |
| RG12 | Un canal est ouvert à tous les membres ; une conversation privée a deux personnes ; seuls les participants écrivent ; seul l'auteur modifie son message. |
| RG13 | Un sujet verrouillé ne reçoit plus de réponse. |
| RG14 | Lire : lecteur ; déposer : contributeur ; modifier ou supprimer le travail d'autrui : éditeur ; gérer : administrateur. |
| RG15 | Un modèle crée ses dossiers, fixe le rôle par défaut et les quotas. |
| RG16 | Un document supprimé va à la corbeille et est purgé après P10 jours ; le stockage est alors libéré. |
| RG17 | Chaque nuit : invitations expirées, espaces archivés P07 jours après leur fin prévue, corbeille purgée. |

Événements : `workplaces.workplace.*`, `workplaces.invitation.*`, `workplaces.request.*`,
`workplaces.document.added`, `workplaces.message.posted`, `workplaces.post.published` (voir `05-etats.md`).
