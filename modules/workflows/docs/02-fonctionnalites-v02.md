# 16 Workflows — Fonctionnalités et règles de la v0.2

Source : reprise de Shelve (`workflow_definitions`, `workflow_steps`, `workflow_transitions`, `workflow_instances`,
`workflow_step_tasks`, `triggers`, `trigger_runs`, `trigger_versions`, `work_calendars`, `work_calendar_holidays`),
adaptée au kit vertical d'Omni.

## Sous-domaines

| Code | Sous-domaine | Objets |
|---|---|---|
| SD01 | Référentiels | Catégorie, calendrier ouvré, jour férié |
| SD02 | Circuits | Définition (versionnée), étape, sortie |
| SD03 | Demandes | Demande, tâche d'étape, liste de contrôle, pièce, signature, observateur, journal |
| SD04 | Absences et externes | Délégation, lien externe |
| SD05 | Automatisation | Déclencheur, version de déclencheur, exécution |

## Règles de gestion

| Règle | Énoncé |
|---|---|
| RG01 | Un circuit publié a au moins une étape, des ordres contigus, et chaque sortie mène à une étape du même circuit ou à la fin. |
| RG02 | Une version publiée ou retirée est figée ; on la modifie par une nouvelle version. Publier retire l'ancienne version publiée du même code. |
| RG03 | Le formulaire est une liste de champs à types fermés (text, textarea, integer, decimal, date, boolean, email, choice) ; aucune formule. |
| RG04 | Les valeurs d'une demande respectent le formulaire (obligatoires, types, options). |
| RG05 | Le demandeur ne décide jamais de sa propre demande, sauf si P05 l'autorise. |
| RG06 | Décide : la personne désignée, un membre de l'unité désignée, le titulaire du poste, ou son délégué. |
| RG07 | Les échéances se comptent en jours ouvrés du calendrier (week-ends et fériés exclus). |
| RG08 | Après une décision, la première sortie du résultat dont la condition est vraie est suivie, sinon la sortie par défaut, sinon l'étape suivante. |
| RG09 | Les points obligatoires de la liste de contrôle sont cochés avant l'approbation. |
| RG10 | Une étape de signature est signée par la personne attendue ; l'empreinte SHA-256 des pièces est conservée. |
| RG11 | Un refus est motivé (P08) et met fin à la demande. |
| RG12 | Seul le demandeur, ou qui voit toutes les demandes, annule ; l'annulation clôt toutes les étapes en attente. |
| RG13 | Une délégation : dates dans l'ordre, pas à soi-même, au plus P06 jours, pas de chaîne. |
| RG14 | Le lien externe est à usage unique, son jeton est haché, il expire après P04 heures. |
| RG15 | Relance après P02 jours d'attente (une par jour au plus), escalade P03 jours ouvrés après l'échéance. |
| RG16 | Un déclencheur agit si ses conditions (toutes ou une) sont vraies et aucune exclusion ; l'action et son résultat sont journalisés. |
| RG17 | Chaque modification d'un déclencheur crée une version ; un déclencheur qui en relance un autre ne dépasse pas la profondeur P07. |
| RG18 | Les pièces s'ajoutent tant que la demande est ouverte ; une pièce de même nom devient une nouvelle version. |

## Événements publiés

`workflows.definition.published`, `workflows.definition.retired`, `workflows.instance.submitted`,
`workflows.instance.approved`, `workflows.instance.rejected`, `workflows.instance.cancelled`,
`workflows.step.assigned`, `workflows.step.decided`, `workflows.step.escalated` (liste exacte : manifeste).
