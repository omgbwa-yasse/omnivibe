# 147 Bureau — Fonctionnalités et règles

| Code | Fonctionnalité |
|---|---|
| F01 | Ranger : dossiers, étiquettes, favoris, récents, recherche dans le texte, corbeille |
| F02 | Déposer un ou plusieurs fichiers, par bouton ou glisser-déposer |
| F03 | Ouvrir un fichier Office dans son éditeur |
| F04 | Dupliquer un document |
| F05 | Créer un document vide ou à partir d'un modèle |
| F06 | Partager avec une personne, une unité ou toute l'entité : consulter, commenter, modifier |
| F07 | Créer un lien daté |
| F08 | Modifier à plusieurs : curseurs, sélection et présence des autres |
| F09 | Versions automatiques et nommées, comparaison, restauration |
| F10 | Commentaires, réponses, mentions @, suggestions à accepter ou refuser |
| F11 | Assistant dans l'éditeur : corriger, reformuler, traduire, résumer, proposer une formule ou un plan de diapositives |
| F12 | Exporter (dont PDF/A), imprimer |
| F13 | Transférer les documents d'une personne qui part |
| F14 | Notes en mosaïque : saisie rapide, liste à cocher, couleur, image, dessin, épingle, archive, étiquettes, rappel |
| F15 | Convertir en PDF/A un document, un PDF, une image ou un texte |
| F16 | Quatre affichages retenus : mosaïque ou liste, avec ou sans vignettes de la première page |

## Règles de gestion
| Règle | Énoncé |
|---|---|
| RG01 | Il faut à la fois le droit du module donné par le poste et un droit sur le document. |
| RG02 | Le droit d'une personne est le plus élevé entre : propriétaire, partage du document, partage d'un dossier au-dessus. |
| RG03 | Commenter demande « commenter » ; modifier demande « modifier » ; partager et jeter reviennent au propriétaire. |
| RG04 | Un fichier ne dépasse pas P02 et les documents d'une personne ne dépassent pas P01. |
| RG05 | Une personne range ses propres documents dans ses propres dossiers (20 niveaux au plus, sans boucle). Le type d'un document ne change pas. |
| RG06 | Un éditeur installé est nécessaire pour écrire ; un contenu illisible ou trop long est refusé. |
| RG07 | Les images sont reconnues à leur contenu : PNG, JPEG, GIF, WebP. Le SVG est refusé. |
| RG08 | Un document jeté disparaît chez tous les autres ; il est supprimé après P03 jours. |
| RG09 | Le fichier d'origine est gardé. Un fichier abîmé, protégé ou anormalement gros une fois décompressé reste un simple fichier à télécharger. |
| RG10 | Un partage vise une seule cible et une personne de l'entité, une seule fois ; il peut avoir une date de fin. |
| RG11 | Créer un lien demande son propre droit, en plus de celui de partager. Un lien dure au plus P07 jours, son jeton n'est montré qu'une fois et il est révocable. Sans compte Omni, il ne donne que la lecture (P08). |
| RG12 | Les modifications simultanées sont fusionnées. Quand le serveur remplace le contenu, chaque éditeur ouvert le recharge. |
| RG13 | L'enregistrement est automatique ; l'écran indique « Enregistré » une fois le contenu écrit. |
| RG14 | Une version n'est créée que si le contenu a changé, au plus toutes les P04 minutes ; P05 versions automatiques sont gardées, les versions nommées toujours. |
| RG15 | L'auteur seul modifie son commentaire ; un fil est fermé par son auteur ou un éditeur ; une suggestion est tranchée par un éditeur. |
| RG16 | L'administrateur transfère les documents d'une personne à une autre sans les lire. |
| RG17 | L'épingle, l'archive et le rappel d'une note sont personnels : les autres personnes ne les voient pas. Un rappel répété est reporté à la prochaine date à venir. |
| RG18 | Un document se convertit en PDF/A s'il a un éditeur, ou s'il est un PDF, une image ou un texte, dans la limite de 1 000 pages. Un fichier déjà déclaré PDF/A est gardé tel quel. |

## Notifications
| Code | Événement | Destinataires |
|---|---|---|
| N01 | Document ou dossier partagé | Personnes visées |
| N02 | Commentaire | Propriétaire et personnes du fil |
| N03 | Mention | Personne mentionnée, si elle peut ouvrir le document |
| N04 | Rappel arrivé à échéance | Personne qui l'a posé |

## Rapport
R01, tableau de bord : nombre de documents, modifiés depuis 7 jours, partagés, commentaires ouverts, versions, stockage. Jamais de nom ni de contenu.

## Droits par défaut
| Action | Membre | Administrateur du module |
|---|---|---|
| Créer, modifier ses documents | Oui | Oui |
| Partager | Oui | Oui |
| Transférer les documents d'une personne | Non | Oui |
| Modèles et paramètres | Non | Oui |
