# 138 Messagerie électronique — Fonctionnalités et règles

| Règle | Énoncé |
|---|---|
| RG01 | Un compte a une adresse valide, des ports entre 1 et 65535, des connexions chiffrées (sauf P05) vers des serveurs des domaines autorisés (P06). |
| RG02 | Le mot de passe est chiffré au repos et n'est jamais renvoyé ; seul le titulaire (ou `manage_account`) le change. |
| RG03 | Une boîte n'est lue que par son titulaire, ses délégués et `view_all` ; on n'envoie que de sa boîte ou en délégué autorisé. |
| RG04 | Un message dont le Message-ID (ou l'empreinte expéditeur + objet + date) existe déjà est mis de côté comme doublon jusqu'à décision. |
| RG05 | Une réponse rejoint la conversation du message auquel elle répond, sinon de ses références, sinon d'un même objet récent (30 jours). |
| RG06 | Seul un brouillon (ou un envoi en échec) s'envoie, depuis un compte actif, avec au moins un destinataire valide, au plus P09 destinataires, un objet ou un texte, des pièces sous P03 Mo. |
| RG07 | Un envoi en échec est repris après 5, 10, 20… minutes, puis marqué « non envoyé » après P04 tentatives. |
| RG08 | À l'import, les règles actives s'appliquent dans l'ordre ; une règle « arrêter » met fin au tri ; un dossier cible appartient au même compte. |
| RG09 | Un message reçu ou envoyé n'est pas modifié (seuls dossier, lu, suivi, étiquettes changent) ; les pièces ne s'ajoutent qu'aux brouillons. |
| RG10 | Une erreur de serveur est enregistrée sur le compte (sans le mot de passe) et le met « en erreur » ; la synchronisation suivante réussie le rétablit ; un compte en pause ne se synchronise pas. |
| RG11 | Le HTML reçu est nettoyé avant affichage. |
| RG12 | La corbeille est purgée après P07 jours. |

Événements : `webmail.message.received`, `webmail.message.sent`, `webmail.message.failed`,
`webmail.duplicate.found`, `webmail.account.failed`, `webmail.account.paused`, `webmail.account.resumed`.
