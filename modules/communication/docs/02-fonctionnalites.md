# 73 Communication — Spécification fonctionnelle

## Arbre

| Code | Fonctionnalité | MoSCoW |
|------|----------------|--------|
| F01 | Recevoir un message par webhook ou saisie | Doit |
| F02 | Boîte de réception (mes conversations, sans agent, en retard, en attente, résolues) | Doit |
| F03 | Répondre, avec ou sans réponse type | Doit |
| F04 | Note interne | Doit |
| F05 | Attribuer ou réattribuer | Doit |
| F06 | Créer une piste CRM depuis une conversation | Doit |
| F07 | Résoudre, rouvrir, clore ; satisfaction | Doit |
| F08 | Contacts presse et listes | Doit |
| F09 | Communiqué : rédaction, validation, embargo, diffusion | Doit |
| F10 | Retombées presse et équivalent publicitaire | Devrait |
| F11 | Annonces internes, ciblage par service, accusé de lecture | Doit |
| F12 | Éléments de marque et droits d'usage | Devrait |
| F13 | Plan de communication et suivi des actions | Devrait |

## Règles de gestion

| Code | Règle | Paramètre |
|------|-------|-----------|
| RG02 | Un message sans expéditeur ou vide est refusé ; un même identifiant externe n'est enregistré qu'une fois | — |
| RG03 | L'expéditeur est rapproché d'un contact par adresse ou numéro (chiffres seuls comparés) | — |
| RG04 | Attribution à l'agent actif du canal le moins chargé, sinon à l'agent par défaut | — |
| RG05 | Nouveau message d'un expéditeur : même conversation ouverte, ou conversation résolue rouverte dans les P03 jours, sinon nouvelle conversation numérotée ; piste CRM créée si le canal le demande et l'expéditeur est inconnu | P01, P03 |
| RG06 | Une réponse par courriel est envoyée ; sur les autres canaux elle est marquée « à envoyer à la main » | — |
| RG07 | La première réponse est horodatée et fait passer la conversation « en attente du client » | — |
| RG08 | Une réponse type inconnue est refusée ; variables `{{ name }}`, `{{ agent }}`, `{{ entity }}` | — |
| RG09 | Satisfaction entre 1 et 5 à la résolution | — |
| RG10 | Échéance de première réponse = réception + délai du canal ou P02 ; dépassée → « en retard » (tâche) | P02 |
| RG11 | Une conversation résolue depuis P04 jours est close (tâche) | P04 |
| RG12 | Validation d'un communiqué par une autre personne que l'auteur | P05 |
| RG13 | Diffusion après validation et jamais avant la fin de l'embargo | P06 |
| RG14 | Fin de visibilité d'une annonce postérieure à son début | — |
| RG16 | Accusé de lecture seulement sur une annonce publiée adressée au lecteur | — |
| RG17 | Un élément de marque a un fichier ou une valeur ; droits datés contrôlés | — |
| RG18 | Une action du plan a une échéance dans l'année du plan | — |

## Critères d'acceptation (extraits, repris dans les tests)

- Étant donné un expéditeur inconnu sur un canal qui crée des pistes, quand un message arrive, alors une conversation `CV-…` est créée avec une piste CRM (`test_rg02_rg05_*`).
- Étant donné deux agents, quand un message arrive, alors il est attribué au moins chargé (`test_rg04_*`).
- Étant donné un communiqué sous embargo, quand on le diffuse, alors l'action est refusée (`test_rg12_rg13_*`).
- Étant donné une annonce qui demande un accusé, quand un salarié confirme sa lecture, alors le taux de lecture augmente (`test_rg14_rg16_*`).

## Notifications

| Code | Événement | Destinataires |
|------|-----------|---------------|
| N01 | communication.message.received | Agent attribué |
| N02 | communication.conversation.overdue | Agent et administrateur du module |
| N03 | communication.press.approved / published | Auteur du communiqué |
| N04 | communication.announcement.published | Salariés des services ciblés |

## Droits par défaut

| Action | Agent | Chargé de communication | Direction | Salarié |
|--------|-------|-------------------------|-----------|---------|
| Voir et répondre aux conversations | ✓ | ✓ | — | — |
| Attribuer, clore | — | ✓ | — | — |
| Rédiger un communiqué | — | ✓ | — | — |
| Valider, diffuser un communiqué | — | — | ✓ | — |
| Publier une annonce | — | ✓ | ✓ | — |
| Lire les annonces | ✓ | ✓ | ✓ | ✓ |
